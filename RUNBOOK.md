# Daily routine

Content calendar (source of truth): Google Sheet `1W25qU-MZt3ToXXqocR5zrZuOOoZ7wfKg7CJsvFUELAM`, tabs Calendar, Products, Trends, Performance, How to use.
Brand rules: the spec document in the project files ("AUTONOMOUS INSTAGRAM MARKETING MANAGER.docx").

## Every morning (Asia/Karachi)
1. Research trends from the last 30 days (perfume, gifting, grooming, Reels formats, Pakistan seasonal moments). Log each one on the Trends tab with source link and source date. Never present an old trend as current.
2. Keep at least 7 days of drafts on the Calendar. Mix: 40% educational, 25% product promotion, 20% entertaining, 15% luxury lifestyle and brand.
3. Only use product names, prices, photos and descriptions from the Products tab or safaalsalam.com. Never invent notes, longevity, projection, discounts or specs. Never name inspiration perfumes. Never write "SEO keywords" in a caption.
4. Make images with `python3 scripts/make_creative.py spec.json`, saving to `posts/<date>/<Post ID>[_n].jpg`. Use the v3 layouts (rendered at 2x, saved at 1080x1350, quality 95): `scene`, `diptych`, `mosaic`, `numbered`, `notes`, `quote`, `shop`. Look at every image before using it. Commit and push, then put the raw URLs (`https://raw.githubusercontent.com/Haider561/safa-alsalam-instagram/main/posts/...`) in the Image URL(s) column, separated by new lines for carousels.
   - Photos: prefer the lifestyle shots on the site (`/upload/galleries/`, `/upload/site_infos/`, each product's second photo) over the plain studio shots. Customer photos are in `/upload/reviews/`; quote reviews word for word with first name and initial only.
   - Visual rotation, so no two days in a row look alike:
     Mon notes breakdown (only notes the site publishes) · Tue customer review or unboxing · Wed lifestyle scene or diptych · Thu mood scene with one product · Fri Jumma or night mood · Sat numbered tips carousel · Sun quiz, mosaic or gift guide. Reels stay 2 to 3 a week as scripts.
   - Never use the same product on two days in a row, or the same main photo twice in one week.
   - Every carousel ends with a `shop` slide: price from the site plus "Tap the link in our bio", "DM us ORDER" and safaalsalam.com.
5. New rows get Status = Draft.

## Publishing (only Status = Approved)
- Image post: `python3 scripts/ig.py publish --image URL --caption-file cap.txt` (caption = Caption + two new lines + Hashtags).
- Carousel: `python3 scripts/ig.py carousel --image URL1 --image URL2 ... --caption-file cap.txt`.
- Story: `python3 scripts/ig.py story --image URL`.
- Reels need a video file; skip and leave a note unless a video link is present.
- On success write media ID and permalink, set Status = Published. On error set Status = Failed and put the error in Notes. Never mark Published without a media ID from Instagram.

## Weekly (Sunday)
Run `python3 scripts/ig.py insights --media ID` for each post published in the last 7 days and `python3 scripts/ig.py account-insights --days 7`. Update the Performance tab and write a short report: best posts, what to change next week.
