# Ngosha Multimedia - Mchapishaji wa Cloud

Mfumo huu unachapisha maudhui ya Ngosha Multimedia (video + carousels) kwenye
Instagram, Facebook Page, TikTok na YouTube **bila PC kuwa imewashwa**, kwa
GitHub Actions (bure) na APIs rasmi za majukwaa.

## Jinsi inavyofanya kazi

1. Maudhui yako kwenye `content/siku-XX/` (`posts.json` + video + picha).
2. GitHub Actions inaamka kila dakika 10 (06:00-22:50 EAT) na kuangalia
   `times` ndani ya `posts.json` ya kila post.
3. Post ikifika muda wake, inachapishwa kwenye jukwaa husika:
   - **Instagram** - carousel au Reel (inahitaji link za umma za picha/video).
   - **Facebook Page** - video au post ya picha nyingi (upload ya faili moja kwa moja).
   - **TikTok** - Content Posting API (`inbox` au `direct`).
   - **YouTube** - `videos.insert` (Shorts).
4. Kila post inaandikwa kwenye `state/posted.json` na `logs/YYYY-MM-DD.md`
   pamoja na kiungo chake, kisha Actions ina-commit kumbukumbu kwenye repo.

Facebook **Profile binafsi** haina API - ile roboti ya PC (`ngosha-videos`)
inabaki kama backup kwa Profile pekee.

## Ratiba

| Muda (EAT) | Kilichopo |
|---|---|
| 07:30 | Video: IG 07:30, FB 07:35, TikTok 07:40, YT 07:45 |
| 13:00 | Carousel IG/FB; slideshow video TikTok/YT |
| 20:00 | Video: IG 20:00, FB 20:05, TikTok 20:10, YT 20:15 |

Muda halisi unatoka kwenye `times` ya kila post - badilisha `posts.json`
ukiwa na mpangilio mwingine. Post inachapishwa endapo muda wake umefika na
haijapita dakika `POSTER_GRACE_MINUTES` (default 120) - hivyo kuchelewa kwa
Actions hakuachi post.

## Muundo

```
content/siku-XX/      posts.json, video-*.mp4, carousel-*/NN.png
poster/               msimbo (planner, state, publishers)
state/posted.json     kumbukumbu ya kila post (hali + link)
logs/YYYY-MM-DD.md    log ya kila siku
docs/MWONGOZO-WA-TOKENS.md   hatua za kupata tokens zote
scripts/              zana za kupata YouTube/TikTok refresh tokens
```

## Kuongeza siku mpya

1. Weka folda `content/siku-04/` yenye `posts.json`, video na carousels
   (muundo ule ule wa `siku-02`).
2. `git add content/siku-04 && git commit -m "siku-04" && git push`
3. Endesha kwa mkono (Actions -> Chapisha Ngosha -> Run workflow) ukiwa
   DRY-RUN kuthibitisha, kisha `dry_run=false` kuchapisha kweli.

Ondoa siku za zamani baada ya wiki 2-4 (`git rm -r content/siku-01`) -
repo inabaki nyepesi.

## Kuwezesha (mara moja)

1. Unda repo ya GitHub **ya umma** (public) - Instagram inahitaji link za
   umma za media (`raw.githubusercontent.com`). Tokens haziko kwenye repo,
   ziko GitHub Secrets, hivyo umma si hatari. Maudhui yenyewe ni ya matangazo.
2. Push mradi huu: `git remote add origin ... && git push -u origin main`.
3. Weka secrets na variables (Settings -> Secrets and variables -> Actions):

| Jina | Aina | Maelezo |
|---|---|---|
| `FB_PAGE_ID` | Variable | ID ya Facebook Page |
| `IG_USER_ID` | Variable | ID ya Instagram Business account |
| `FB_PAGE_TOKEN` | Secret | Page access token ya muda mrefu |
| `YOUTUBE_CLIENT_ID` | Secret | OAuth client (Desktop) |
| `YOUTUBE_CLIENT_SECRET` | Secret | OAuth client secret |
| `YOUTUBE_REFRESH_TOKEN` | Secret | Kutoka `scripts/get_youtube_token.py` |
| `TIKTOK_CLIENT_KEY` | Secret | App key ya TikTok |
| `TIKTOK_CLIENT_SECRET` | Secret | App secret |
| `TIKTOK_REFRESH_TOKEN` | Secret | Kutoka `scripts/get_tiktok_token.py` |
| `POSTER_DRY_RUN` | Variable | `1` = hachapishi (jaribio), `0` = live |
| `TIKTOK_MODE` | Variable | `inbox` (bila audit) au `direct` |
| `POSTER_GRACE_MINUTES` | Variable | Hiari, default `120` |

Hatua kamili za kupata kila token: **[docs/MWONGOZO-WA-TOKENS.md](docs/MWONGOZO-WA-TOKENS.md)**.

4. Jaribu kwanza: Actions -> Chapisha Ngosha -> Run workflow (`dry_run=true`).
   Angalia `logs/` na `state/posted.json` kwenye commit ya bot.
5. Ukiwa tayari: weka `POSTER_DRY_RUN=0` (au dispatch na `dry_run=false`).

## Kumbukumbu na ripoti

- `state/posted.json` - hali ya kila post: `posted` / `dry_run` / `error`,
  id ya nje, link, idadi ya majaribio.
- `logs/YYYY-MM-DD.md` - jedwali la kila siku: muda, post, jukwaa, hali, kiungo.
- Post yenye `error` inajaribiwa mara 3 (`POSTER_MAX_ATTEMPTS`), kisha inaachwa.
- Hakuna kutuma ripoti kwa WhatsApp/email kwa sasa (uamuzi wa mmiliki: log tu).

## Comment -> auto-DM (bila msimbo)

API ya bure ya kujibu comment kwa DM haipo; tumia zana ya bure ya Meta:

1. Meta Business Suite -> Inbox -> Automations -> Unda automation mpya.
2. Kichocheo: "Comment on a post" -> chagua post -> neno maalum (mf. `PROMPT`).
3. Kitendo: "Send message" na kiungo/maelezo.
4. Washa automation. Inafanya kazi kwa Instagram + Facebook Page.

## Sheria za mradi

- Zana za bure tu. Hakuna tokens/siri kwenye repo - GitHub Secrets pekee.
- CTA zisiahidi kitu kisichopo.
- Muziki wa video: **Kali Fusion Overture.mp3** pekee (hii ni kazi ya
  utengenezaji wa video, si ya kuchapisha).
- Lugha ya nyaraka na log: Kiswahili.

## Maendeleo ya ndani (bila tokens)

```bash
pip install -r requirements.txt
python -m poster.main check                       # kagua maudhui
python -m poster.main run --now 2026-12-02T07:35  # dry-run ya muda ulioiga
python -m unittest discover -s tests              # vipimo
```

`POSTER_DRY_RUN` ni `1` kwa default, hivyo hata ukiendesha bila tokens
hakuna kinachochapishwa - kinaandikwa tu kama `dry_run`.
