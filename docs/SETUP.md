# Owner setup (one time)

Everything below is free. None of it needs a card. Do the steps in this order; each one
unlocks a part of the system. Paste values into **GitHub → strange-curve-media → Settings →
Secrets and variables → Actions → New repository secret**. Never paste them in chat.

## 0. GitHub (cost guard)
- Billing: keep **no payment method** on the GitHub account (or a $0 Actions spending limit).
  Then Actions stops at the free 2,000 minutes instead of billing.

## 1. AI stills: Cloudflare Workers AI (recommended first; biggest quality jump)
1. Sign up at dash.cloudflare.com (free plan).
2. Account ID: shown on the dashboard sidebar -> secret `CF_ACCOUNT_ID`.
3. My Profile -> API Tokens -> Create Token -> Custom: permission *Account · Workers AI · Read*
   (Read is enough to run models) -> secret `CF_API_TOKEN`.
The free plan blocks requests past 10,000 neurons/day; it cannot bill you.

## 2. Stock video: Pexels
1. pexels.com/api -> sign up -> "Your API key" -> secret `PEXELS_API_KEY`.

## 3. YouTube (brand channel @strangecurve)
1. console.cloud.google.com -> new project "strange-curve" -> APIs & Services -> enable
   **YouTube Data API v3** and **YouTube Analytics API**.
2. OAuth consent screen: External, app name "Strange Curve uploader", your email; scopes
   `youtube.upload`, `youtube.readonly`, `yt-analytics.readonly`; add yourself as test user;
   then **Publish app** (In production). Unverified is fine for your own account; it avoids
   refresh tokens expiring after 7 days.
3. Credentials -> Create OAuth client ID -> type *Web application*, redirect URI
   `https://developers.google.com/oauthplayground`. Copy client ID/secret ->
   secrets `YT_CLIENT_ID`, `YT_CLIENT_SECRET`.
4. developers.google.com/oauthplayground -> gear icon -> "Use your own OAuth credentials" ->
   paste them -> authorise the three scopes above -> **choose the Strange Curve channel** when
   asked -> "Exchange authorization code for tokens" -> copy the refresh token ->
   secret `YT_REFRESH_TOKEN`.
5. Expect uploads to be forced **private** until the API project passes Google's YouTube API
   audit (form: support.google.com/youtube/contact/yt_api_form). The publish log records the
   privacy YouTube actually applied.

## 4. Facebook Page + Instagram Reels
Prerequisites: Instagram @strangecurve switched to a **Professional (Creator or Business)**
account and **linked to the Strange Curve Facebook Page**.
1. developers.facebook.com -> My Apps -> Create app -> type *Business* (owned by you).
2. Add use cases: *Manage everything on your Page* and *Manage messaging & content on Instagram*.
3. Tools -> Graph API Explorer -> select the app -> User token with: `pages_show_list`,
   `pages_read_engagement`, `pages_manage_posts`, `pages_manage_engagement`, `read_insights`,
   `pages_read_user_content`, `instagram_basic`,
   `instagram_content_publish`, `instagram_manage_insights`, `business_management`.
4. Access Token Debugger -> "Extend Access Token" (60-day user token). Back in the Explorer
   with that token, run `me/accounts?fields=id,name,access_token,instagram_business_account`.
   The Page `access_token` derived from a long-lived user token does not expire.
5. Secrets: `META_PAGE_ID` (Page id), `META_PAGE_TOKEN` (Page access_token),
   `IG_USER_ID` (instagram_business_account.id).
Standard Access is enough for a business you own; no App Review.

## 5. TikTok (optional, limited)
TikTok forces API posts from unaudited apps to **private**. Options:
- (a) Recommended for now: the review issue links the MP4; post it from the TikTok app.
- (b) Create an app at developers.tiktok.com with Login Kit + Content Posting API (needs a
  website URL, terms and privacy pages), authorise @strangecurve, and add `TT_CLIENT_KEY`,
  `TT_CLIENT_SECRET`, `TT_REFRESH_TOKEN`. Posts arrive private; tap to make public. Apply for
  the audit to lift that.

## 6. Daily approvals
Each day a **Review SC-XXXX** issue appears (GitHub mobile app works). Watch the MP4 in the
linked release. Add label `approved` to publish to every configured platform, or `rejected`.
After 5 approved videos you can set `"auto_publish": true` in `config/pipeline.json`.
