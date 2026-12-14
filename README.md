# Safa Alsalam Instagram

Scripts and post images for the Safa Alsalam Instagram account.

- `posts/YYYY-MM-DD/` holds the finished JPEG images for each post. Instagram fetches them from their raw GitHub links, which is why this repository is public.
- `scripts/make_creative.py` makes the post images from real product photos on safaalsalam.com.
- `scripts/ig.py` publishes approved posts and reads results through the Instagram Graph API.
- `RUNBOOK.md` is the daily routine the automated manager follows.

No access tokens are stored here. The Instagram token is kept as a secret in the cloud environment.

Fonts in `scripts/fonts/` are Playfair Display and Montserrat, under the SIL Open Font License.
