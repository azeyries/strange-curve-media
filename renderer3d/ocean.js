// Deep water for the 3D Shorts: HDR drawing, light beams you can see (ray-marched, with real shadows in them),
// glow around small lights, bloom, and drifting specks. A scene returns { render: water.render } from tell().
import { THREE, R, scene, cam, W, H, rng } from "./kit.js";
const Q = 4, w = W / Q, h = H / Q, half = { type: THREE.HalfFloatType, depthBuffer: false };
const main = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(W, H, THREE.UnsignedIntType) });
const vol = new THREE.WebGLRenderTarget(w, h, half), b1 = new THREE.WebGLRenderTarget(w, h, half), b2 = new THREE.WebGLRenderTarget(w, h, half), b3 = new THREE.WebGLRenderTarget(w / 4, h / 4, half), b4 = new THREE.WebGLRenderTarget(w / 4, h / 4, half);
const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), qs = new THREE.Scene(); qs.add(quad); quad.frustumCulled = false;
const pass = (frag, uniforms) => new THREE.ShaderMaterial({ uniforms, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: "varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }", fragmentShader: "varying vec2 v;\n" + frag });
const draw = (m, rt) => { quad.material = m; R.setRenderTarget(rt); R.render(qs, ortho); };
const NB = 3, NG = 3, V3 = () => new THREE.Vector3(), arr = (n, f) => Array.from({ length: n }, f);
const U = { // shared by the beams and the specks
  bPos: { value: arr(NB, V3) }, bDir: { value: arr(NB, () => new THREE.Vector3(0, 0, 1)) }, bCol: { value: arr(NB, V3) }, bCos: { value: new Array(NB).fill(0.9) }, bLen: { value: new Array(NB).fill(30) },
  gPos: { value: arr(NG, V3) }, gCol: { value: arr(NG, V3) }, T: { value: 0 } };
const HEAD = `uniform vec3 bPos[${NB}], bDir[${NB}], bCol[${NB}], gPos[${NG}], gCol[${NG}]; uniform float bCos[${NB}], bLen[${NB}], T;
float beam(int i, vec3 p){ vec3 q=p-bPos[i]; float d=length(q)+1e-4, c=dot(q/d,bDir[i]); return smoothstep(bCos[i],mix(bCos[i],1.,.75),c)*exp(-d*.055)/(1.+d*.35)*(1.-smoothstep(bLen[i]*.6,bLen[i],d)); }
`;
const volM = pass(`#include <packing>
${HEAD}uniform sampler2D tD, s0, s1; uniform mat4 inv, m0, m1; uniform vec3 eye; uniform float shOn;
float h3(vec3 p){ p=fract(p*.3183099+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float n3(vec3 x){ vec3 i=floor(x),f=fract(x); f=f*f*(3.-2.*f); return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z); }
float lit(sampler2D s, mat4 m, vec3 p){ vec4 q=m*vec4(p,1.); q.xyz/=q.w; if(q.w<=0.||q.x<0.||q.x>1.||q.y<0.||q.y>1.) return 1.; return step(q.z-.0006,unpackRGBAToDepth(texture2D(s,q.xy))); }
void main(){
  vec4 f=inv*vec4(v*2.-1.,texture2D(tD,v).x*2.-1.,1.); vec3 rd=f.xyz/f.w-eye; float far=length(rd); rd/=far; far=min(far,90.); vec3 sum=vec3(0.);
  float j=fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715))));
  for(int i=0;i<${NB};i++){ if(bCol[i].x+bCol[i].y+bCol[i].z<=0.) continue;
    vec3 co=eye-bPos[i]; float c2=bCos[i]*bCos[i], dv=dot(rd,bDir[i]), dc=dot(co,bDir[i]), a=dv*dv-c2, b=dv*dc-c2*dot(rd,co), c=dc*dc-c2*dot(co,co), D=b*b-a*c; float t0=0., t1=far;
    if(a<0.){ if(D<=0.) continue; float s=sqrt(D), x=(-b+s)/a, y=(-b-s)/a; t0=min(x,y); t1=max(x,y); if(dc+dv*(t0+t1)*.5<0.) continue; }
    else if(D>0.){ float s=sqrt(D), x=(-b+s)/a, y=(-b-s)/a; if(dv>0.) t0=max(x,y); else t1=min(x,y); }
    if(abs(dv)>1e-4){ float e=(bLen[i]-dc)/dv; if(dv>0.) t1=min(t1,e); else t0=max(t0,e); }
    t0=max(t0,0.); t1=min(t1,far); if(t1<=t0) continue;
    float dt=(t1-t0)/22., ac=0.;
    for(int k=0;k<22;k++){ float t=t0+(float(k)+j)*dt; vec3 p=eye+rd*t; float e=beam(i,p); if(e<.0004) continue; if(shOn>.5){ if(i==0) e*=lit(s0,m0,p); else if(i==1) e*=lit(s1,m1,p); }
      ac+=e*(.55+.9*n3(p*.9+vec3(0.,-T*.12,T*.18)))*exp(-t*.03); }
    float ph=.55+.75*pow(.5-.5*dv,2.); sum+=bCol[i]*ac*dt*ph; }
  for(int i=0;i<${NG};i++){ if(gCol[i].z+gCol[i].x<=0.) continue; vec3 q=gPos[i]-eye; float tc=dot(q,rd), r=sqrt(max(dot(q,q)-tc*tc,0.)+.004); sum+=gCol[i]*(atan((far-tc)/r)+atan(tc/r))/r*exp(-r*1.1-length(q)*.05); }
  gl_FragColor=vec4(sum,1.); }`, { ...U, tD: { value: main.depthTexture }, s0: { value: null }, s1: { value: null }, m0: { value: new THREE.Matrix4() }, m1: { value: new THREE.Matrix4() }, inv: { value: new THREE.Matrix4() }, eye: { value: V3() }, shOn: { value: 0 } });
const brightM = pass(`uniform sampler2D t; uniform vec2 px; void main(){ vec3 c=vec3(0.); for(int i=0;i<4;i++){ vec3 s=texture2D(t,v+px*vec2(i<2?-1.:1.,(i==0||i==2)?-1.:1.)).rgb; c+=min(max(s-.85,0.),vec3(6.)); } gl_FragColor=vec4(c*.25,1.); }`, { t: { value: main.texture }, px: { value: new THREE.Vector2(1 / W, 1 / H) } });
const blurM = pass(`uniform sampler2D t; uniform vec2 d; void main(){ vec3 c=texture2D(t,v).rgb*.196; for(int i=1;i<5;i++){ float w=i==1?.176:i==2?.121:i==3?.066:.039; c+=(texture2D(t,v+d*float(i)).rgb+texture2D(t,v-d*float(i)).rgb)*w; } gl_FragColor=vec4(c,1.); }`, { t: { value: null }, d: { value: new THREE.Vector2() } });
const outM = pass(`uniform sampler2D t, vl, a, b; uniform vec2 q; uniform float ex, T; 
vec3 aces(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
void main(){ vec3 m=vec3(0.); for(int i=0;i<4;i++) m+=texture2D(vl,v+q*vec2(i<2?-.9:.9,(i==0||i==2)?-.9:.9)).rgb*.25;
  vec3 c=texture2D(t,v).rgb+m+texture2D(a,v).rgb*.55+texture2D(b,v).rgb*.5; c=aces(c*ex); c=mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));
  c+=(fract(sin(dot(gl_FragCoord.xy+T*61.,vec2(12.9898,78.233)))*43758.5453)-.5)*.016; gl_FragColor=vec4(c,1.); }`, { t: { value: main.texture }, vl: { value: vol.texture }, a: { value: b1.texture }, b: { value: b3.texture }, q: { value: new THREE.Vector2(1 / w, 1 / h) }, ex: { value: 1 }, T: U.T });
const blur = (src, tmp, s) => { const d = blurM.uniforms; d.t.value = src.texture; d.d.value.set(s / src.width, 0); draw(blurM, tmp); d.t.value = tmp.texture; d.d.value.set(0, s / src.height); draw(blurM, src); };

// ---------- specks ("marine snow"): a box of points that follows the camera, lit by the beams ----------
const q = rng(5), SN = 5200, sp = new Float32Array(SN * 3).map(() => q()), sg = new THREE.BufferGeometry(); sg.setAttribute("position", new THREE.BufferAttribute(sp, 3));
const snowM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, uniforms: U,
  vertexShader: HEAD + `varying vec3 c; varying float s; void main(){ vec3 B=vec3(22.,22.,22.); vec3 p=position*B+vec3(sin(T*.3+position.y*40.)*.25,-T*.11*(.6+position.x),T*.05); p=cameraPosition+mod(p-cameraPosition,B)-B*.5;
    vec4 m=viewMatrix*vec4(p,1.); gl_Position=projectionMatrix*m; float d=-m.z, r=.004+.011*fract(position.z*91.7); s=clamp(r*2300./max(d,.4),1.,13.); gl_PointSize=s;
    c=vec3(.012,.03,.042); for(int i=0;i<${NB};i++) c+=bCol[i]*beam(i,p)*5.; for(int i=0;i<${NG};i++){ vec3 e=p-gPos[i]; c+=gCol[i]*.9/(dot(e,e)+.06); } c=min(c,vec3(2.2)); c*=exp(-d*.07)*smoothstep(.25,1.1,d)*min(1.,pow(r*2300./max(d,.4),2.))*.6; if(s>7.) c*=.55; }`,
  fragmentShader: "varying vec3 c; varying float s; void main(){ float r=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(c*(1.-smoothstep(s>3.?.2:.9,1.,r)),1.); }" });
const snow = new THREE.Points(sg, snowM); snow.frustumCulled = false; snow.renderOrder = 50; scene.add(snow);

export const water = {
  snow, exposure: 1,
  beam(i, pos, dir, color, power, angle, len = 34) { U.bPos.value[i].copy(pos); U.bDir.value[i].copy(dir).normalize(); U.bCol.value[i].set(color.r, color.g, color.b).multiplyScalar(power); U.bCos.value[i] = Math.cos(angle); U.bLen.value[i] = len; },
  glow(i, pos, color, power) { U.gPos.value[i].copy(pos); U.gCol.value[i].set(color.r, color.g, color.b).multiplyScalar(power); },
  shadows: [], // the two SpotLights behind beams 0 and 1
  render(t) {
    U.T.value = t; R.setRenderTarget(main); R.render(scene, cam); const u = volM.uniforms, on = this.shadows.length === 2 && this.shadows[0].shadow.map && this.shadows[1].shadow.map;
    u.inv.value.copy(cam.projectionMatrix).multiply(cam.matrixWorldInverse).invert(); u.eye.value.copy(cam.position); u.shOn.value = on ? 1 : 0;
    if (on) { u.s0.value = this.shadows[0].shadow.map.texture; u.s1.value = this.shadows[1].shadow.map.texture; u.m0.value.copy(this.shadows[0].shadow.matrix); u.m1.value.copy(this.shadows[1].shadow.matrix); }
    draw(volM, vol); draw(brightM, b1); blur(b1, b2, 1); blurM.uniforms.t.value = b1.texture; blurM.uniforms.d.value.set(1 / w, 1 / h); draw(blurM, b3); blur(b3, b4, 1.4); outM.uniforms.ex.value = this.exposure; draw(outM, null);
  } };
