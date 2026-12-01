# Mwongozo wa kupata tokens za majukwaa

Kila token inaenda **GitHub Secrets/Variables** pekee - kamwe usiiandike
kwenye faili ya repo. Hatua hizi zote ni za bure.

---

## 1. Meta: Facebook Page + Instagram Business

### 1.1 Andaa akaunti (mara moja)

1. Instagram iwe **Business** au **Creator**: Instagram app -> Settings ->
   Account type and tools -> Switch to professional account.
2. Unganisha IG na Facebook Page: Meta Business Suite
   (business.facebook.com) -> Settings -> Accounts -> Instagram accounts ->
   Add. Hakikisha Page ipo chini ya Business yako.

### 1.2 Unda app ya developer

1. Nenda https://developers.facebook.com -> **My Apps** -> **Create App**.
2. Chagua **Other** -> **Business**, weka jina (mf. `Ngosha AutoPost`).
3. Kwenye dashboard ya app, ongeza bidhaa **Facebook Login** (si lazima
   kuitumia) na hakikisha **Instagram** ipo.
4. App Settings -> Basic: chukua **App ID** na **App Secret** (huzihitaji
   kwenye secrets zetu, lakini zitumike ku-extend token).

### 1.3 Pata Page token ya muda mrefu

1. Fungua Graph API Explorer: https://developers.facebook.com/tools/explorer/
2. Chagua app yako, kisha **Get User Access Token** na ruhusa hizi:
   - `pages_show_list`
   - `pages_manage_posts`
   - `pages_read_engagement`
   - `instagram_basic`
   - `instagram_content_publish`
   - `business_management`
3. Ingia na uidhinishe. Utapata **short-lived user token**.
4. Iongeze muda: Tools -> **Access Token Debugger** -> bandika token ->
   **Extend Access Token** (siku 60).
5. Kwa token hiyo ya siku 60, fanya simu:
   `GET /me/accounts?fields=id,name,access_token`
   -> chukua `access_token` ya Page yako. Hii ni **page token ya muda mrefu**
   (haiishi muda mfupi; itaisha tu ukiibadilisha password/kuondoa ruhusa).
6. `GET /{PAGE_ID}?fields=instagram_business_account` ->
   `instagram_business_account.id` ni **IG_USER_ID**.

Weka:
- `FB_PAGE_ID` (Variable) = id ya Page
- `IG_USER_ID` (Variable) = id ya IG business account
- `FB_PAGE_TOKEN` (Secret) = page token

> **Kumbuka:** App ikiwa **Development mode**, inafanya kazi kwa akaunti
> zenye role kwenye app (wewe). Kuchapisha kwa umma kwa muda mrefu
> kunahitaji **App Review** ya `instagram_content_publish` na
> `pages_manage_posts` (bure, siku kadhaa). Anza na Dev mode, omba review
> baadaye.

### 1.4 Jaribu haraka

```
GET /{PAGE_ID}?fields=name,access_token&access_token={FB_PAGE_TOKEN}
GET /{IG_USER_ID}?fields=username&access_token={FB_PAGE_TOKEN}
```

Zote zikirejesha majibu sahihi, tokens ziko sawa.

---

## 2. YouTube (Data API v3)

### 2.1 Andaa Google Cloud

1. https://console.cloud.google.com -> **Create project** (mf. `ngosha-post`).
2. **APIs & Services** -> Library -> tafuta **YouTube Data API v3** -> Enable.
3. **OAuth consent screen**:
   - User type: **External**, jaza jina na email.
   - Scopes: ongeza `https://www.googleapis.com/auth/youtube.upload`.
   - Test users: ongeza email yako.
   - **Muhimu:** bofya **Publish app** (In production). Ukiiacha *Testing*,
     refresh token inaisha baada ya **siku 7** na mfumo utagoma kila wiki.
     App isiyothibitishwa (unverified) bado inafanya kazi kwa akaunti yako
     ikionyesha onyo la "unverified app" - hilo ni sawa kwa matumizi ya
     mmiliki. (`youtube.upload` ni sensitive scope; uthibitisho kamili ni
     hiari kwa matumizi ya ndani.)
4. **Credentials** -> Create credentials -> **OAuth client ID** ->
   Application type: **Desktop app** -> Download JSON, weka jina
   `client_secret.json` kwenye folda hii ya mradi (imekwisha kuwa
   `gitignore`).

### 2.2 Pata refresh token

```bash
pip install google-auth-oauthlib
python scripts/get_youtube_token.py client_secret.json
```

Itafungua browser; ingia kwa **channel ya Ngosha Multimedia** na idhinisha.
Script itaonyesha `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` na
`YOUTUBE_REFRESH_TOKEN` - weka kwenye Secrets.

---

## 3. TikTok (Content Posting API)

### 3.1 Unda app

1. https://developers.tiktok.com -> **Manage apps** -> **Connect an app**.
2. Ongeza bidhaa **Content Posting API**.
3. Scopes: `video.upload` (**inbox** - haihitaji audit) na, ikiwa umeomba
   audit, `video.publish` (**direct**).
4. **Redirect URI**: weka `http://localhost:8080/callback`.
5. Chukua **Client key** na **Client secret**.

### 3.2 Pata refresh token

```bash
python scripts/get_tiktok_token.py
```

(Itakudai client key/secret; unaweza kuziweka kama env vars
`TIKTOK_CLIENT_KEY`/`TIKTOK_CLIENT_SECRET` au kuzibandika.)
Script itafungua browser; idhinisha kwa akaunti `@ngoshachatbot`, kisha
itaonyesha `TIKTOK_REFRESH_TOKEN`.

Weka:
- `TIKTOK_CLIENT_KEY` (Secret)
- `TIKTOK_CLIENT_SECRET` (Secret)
- `TIKTOK_REFRESH_TOKEN` (Secret)
- `TIKTOK_MODE` (Variable): `inbox` kuanza; `direct` baada ya audit ya
  `video.publish`.

> **Inbox mode:** video inatumwa kwenye inbox ya app ya TikTok; mwenye
> akaunti anafungua app na kubonyeza "Post" (dakika moja kwa siku kwa
> TikTok). **Direct mode** (baada ya audit) inachapisha moja kwa moja.
> Refresh token ya TikTok inadumu siku 365; mfumo unaandika onyo kwenye
> log ukiwa unahitaji kuisasisha.

---

## 4. GitHub

1. Unda repo **public** (mf. `ngosha-autopost`).
2. Push msimbo huu.
3. Settings -> Secrets and variables -> **Actions**:
   - Variables: `FB_PAGE_ID`, `IG_USER_ID`, `POSTER_DRY_RUN=1`,
     `TIKTOK_MODE=inbox`.
   - Secrets: `FB_PAGE_TOKEN`, `YOUTUBE_CLIENT_ID`,
     `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`,
     `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REFRESH_TOKEN`.
4. Actions -> **Chapisha Ngosha** -> Run workflow (`dry_run=true`) ->
   angalia kumbukumbu.
5. Ikifanikiwa, weka `POSTER_DRY_RUN=0` au dispatch `dry_run=false`.

> Repo lazima iwe **public** kwa Instagram (media link za umma). Siri
> haziko kwenye repo - ziko Secrets. Usiweke kamwe token kwenye `content/`.

---

## 5. Matatizo ya kawaida

| Dalili | Suluhisho |
|---|---|
| `Instagram container` error 9004/36003 | Picha si link ya umma au si JPG/PNG sahihi; hakikisha repo ni public. |
| IG `media_publish` error | Container bado processing; mfumo unasubiri dakika 5 - jaribu tena. |
| YouTube `invalid_grant` | Refresh token imeisha (app ilikuwa Testing > siku 7) - tengeneza upya. |
| TikTok `access_token_invalid` | Refresh token imebadilishwa - endesha `get_tiktok_token.py` upya na sasisha secret. |
| Facebook error 190 | Token imeisha/imebatilishwa - tengeneza page token upya. |
| Post haikuchapishwa | Angalia `state/posted.json` (`error` + `note`) na `logs/`. |
