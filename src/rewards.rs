//! The account's standing on Divoom: its level, points and the day's
//! missions (`community rewards`), and the gallery's running contest with
//! Divoom's announcements (`community contest`). docs/divoom-app.md,
//! "Rewards and contests", has the commands.

use pk_cli_core::CliError;
use serde::Serialize;
use serde_json::{json, Value};

use crate::community::{date, list, num, one_line, text};

/// Announcements read: the forum's first page as the app opens it.
pub const ANNOUNCEMENTS: i64 = 8;

/// The day's missions, as the app's level screen lists them
/// (`CloudLevelFragment`): `EveryDayMission`'s field, the app's name, the
/// experience each completion gives and how many count a day. The app shows
/// a mission done when its field is not 0.
const MISSIONS: [(&str, &str, &str, u32, u32); 7] = [
    ("MissionLogin", "login", "Daily Login", 10, 1),
    (
        "MissionDesign",
        "design",
        "Complete and Upload Pixel Artwork",
        15,
        1,
    ),
    ("MissionAI", "ai", "Complete AI Art Creation", 10, 1),
    (
        "MissionFillGame",
        "coloring",
        "Complete Coloring Game",
        15,
        1,
    ),
    ("MissionFollow", "follow", "Follow Other Users", 5, 3),
    (
        "MissionComment",
        "comment",
        "Comment on Others' Pixel Works",
        2,
        3,
    ),
    ("MissionShare", "share", "Share Pixel Artwork", 10, 1),
];

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Mission {
    pub key: &'static str,
    pub name: &'static str,
    pub done: bool,
    /// Experience per completion.
    pub experience: u32,
    /// Completions that count a day.
    pub per_day: u32,
}

/// Where the account stands: `GetSomeoneInfoV2` on its own id for the
/// points and level, `EveryDayMission` for the experience and missions.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Standing {
    pub level: i64,
    /// The app's name for the level's band: its cat.
    pub tier: &'static str,
    /// The points the shop takes (`Score`).
    pub points: i64,
    /// Experience still needed for the next level.
    pub experience_to_next_level: i64,
    /// The experience the next level takes in all.
    pub next_level_experience: i64,
    pub missions: Vec<Mission>,
}

/// The app's band for a level (`CloudLevelFragment.A2`).
pub fn tier(level: i64) -> &'static str {
    match level {
        24.. => "Diamond Cat",
        16.. => "Gold Cat",
        8.. => "Silver Cat",
        _ => "Bronze Cat",
    }
}

fn need(v: &Value, key: &str, command: &str) -> Result<i64, CliError> {
    num(&v[key]).ok_or_else(|| CliError::Upstream(format!("Divoom's {command} answered no {key}")))
}

/// The standing from the account's profile and its missions.
pub fn standing(profile: &Value, missions: &Value) -> Result<Standing, CliError> {
    let level = need(profile, "Level", "GetSomeoneInfoV2")?;
    Ok(Standing {
        level,
        tier: tier(level),
        points: need(profile, "Score", "GetSomeoneInfoV2")?,
        experience_to_next_level: need(missions, "DiffExp", "EveryDayMission")?,
        next_level_experience: need(missions, "NextLevelTotalExp", "EveryDayMission")?,
        missions: MISSIONS
            .iter()
            .map(|(field, key, name, experience, per_day)| {
                Ok(Mission {
                    key,
                    name,
                    done: need(missions, field, "EveryDayMission")? != 0,
                    experience: *experience,
                    per_day: *per_day,
                })
            })
            .collect::<Result<_, CliError>>()?,
    })
}

/// `Mall/GetListV2`'s fields: the app sends `Langue` (sic).
pub fn shop_request() -> Value {
    json!({"Langue": "en"})
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct ShopItem {
    pub mall_id: i64,
    pub name: String,
    pub points: i64,
    /// The account has the points for it.
    pub affordable: bool,
}

/// The points shop, cheapest first.
pub fn shop(v: &Value, points: i64) -> Result<Vec<ShopItem>, CliError> {
    let mut items = list(v, "MallList", "Mall/GetListV2")?
        .iter()
        .map(|m| {
            let cost = need(m, "Score", "Mall/GetListV2")?;
            Ok(ShopItem {
                mall_id: need(m, "MallId", "Mall/GetListV2")?,
                name: one_line(&text(&m["Name"]), 80),
                points: cost,
                affordable: cost <= points,
            })
        })
        .collect::<Result<Vec<_>, CliError>>()?;
    items.sort_by_key(|i| (i.points, i.mall_id));
    Ok(items)
}

/// The running contest's key (`Cloud/GetMatchInfo`), or none between
/// contests.
pub fn contest_key(v: &Value) -> Option<String> {
    Some(text(&v["MatchKey"]).trim().to_string()).filter(|k| !k.is_empty())
}

/// `Tag/GetTagInfo`'s fields for a contest's tag.
pub fn tag_request(key: &str) -> Value {
    json!({"TagName": key})
}

/// How many entries and artists a contest has (`GalleryCnt`, `UserCnt`).
pub fn entries(v: &Value) -> Result<(i64, i64), CliError> {
    Ok((
        need(v, "GalleryCnt", "Tag/GetTagInfo")?,
        need(v, "UserCnt", "Tag/GetTagInfo")?,
    ))
}

/// What a contest entry's title starts with: the key and a plus, then
/// the entry's name.
pub fn entry_title_prefix(key: &str) -> String {
    format!("{key}+")
}

/// `Forum/GetList`'s fields for the first page, as the app opens it.
pub fn forum_request() -> Value {
    json!({"StartNum": 1, "EndNum": ANNOUNCEMENTS, "Language": "en", "RegionId": 0, "Tag": 0})
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Announcement {
    pub forum_id: i64,
    pub title: String,
    pub date: Option<String>,
    /// The article's page. Divoom's posts are mostly pictures, so the page
    /// is the way to read one.
    pub url: String,
    /// Kept at the top of the forum (the first `HeaderNum`).
    pub pinned: bool,
}

/// An article's page on Divoom's site.
pub fn article_url(forum_id: i64) -> String {
    format!("https://m.divoom-gz.com/article.php?ArticleID={forum_id}&Flag=0")
}

/// The forum's posts, newest first.
pub fn announcements(v: &Value) -> Result<Vec<Announcement>, CliError> {
    let pinned = num(&v["HeaderNum"]).unwrap_or(0);
    let mut out = list(v, "ForumList", "Forum/GetList")?
        .iter()
        .enumerate()
        .map(|(i, f)| {
            let forum_id = need(f, "ForumId", "Forum/GetList")?;
            Ok(Announcement {
                forum_id,
                title: one_line(&text(&f["Title"]), 120),
                date: date(&f["Date"]),
                url: article_url(forum_id),
                pinned: (i as i64) < pinned,
            })
        })
        .collect::<Result<Vec<_>, CliError>>()?;
    out.sort_by(|a, b| b.date.cmp(&a.date));
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fixture(name: &str) -> Value {
        let p = format!("{}/tests/fixtures/{name}", env!("CARGO_MANIFEST_DIR"));
        serde_json::from_str(&std::fs::read_to_string(&p).unwrap()).unwrap()
    }

    #[test]
    fn the_standing_reads_points_level_and_missions() {
        let s = standing(
            &fixture("community-someone-followed.json"),
            &fixture("rewards-missions.json"),
        )
        .unwrap();
        assert_eq!((s.level, s.tier, s.points), (10, "Silver Cat", 4200));
        assert_eq!(
            (s.experience_to_next_level, s.next_level_experience),
            (120, 400)
        );
        let done: Vec<&str> = s
            .missions
            .iter()
            .filter(|m| m.done)
            .map(|m| m.key)
            .collect();
        assert_eq!(done, ["login", "design", "follow"]);
        let follow = s.missions.iter().find(|m| m.key == "follow").unwrap();
        assert_eq!((follow.experience, follow.per_day), (5, 3));
        assert!(standing(&json!({}), &fixture("rewards-missions.json")).is_err());
        assert!(standing(&fixture("community-someone-followed.json"), &json!({})).is_err());
    }

    #[test]
    fn tiers_follow_the_app() {
        assert_eq!(
            [1, 7, 8, 15, 16, 23, 24, 40].map(tier),
            [
                "Bronze Cat",
                "Bronze Cat",
                "Silver Cat",
                "Silver Cat",
                "Gold Cat",
                "Gold Cat",
                "Diamond Cat",
                "Diamond Cat"
            ]
        );
    }

    #[test]
    fn the_shop_lists_cheapest_first_and_what_the_points_buy() {
        let items = shop(&fixture("rewards-shop.json"), 4200).unwrap();
        let names: Vec<(&str, i64, bool)> = items
            .iter()
            .map(|i| (i.name.as_str(), i.points, i.affordable))
            .collect();
        assert_eq!(
            names,
            [
                ("Discount of Divoom Shop 2$", 2000, true),
                ("30% off", 77400, false),
                ("Dummy Speaker", 258000, false),
            ]
        );
        assert_eq!(shop_request(), json!({"Langue": "en"}));
        assert!(shop(&json!({}), 0).is_err());
    }

    #[test]
    fn the_contest_has_a_key_counts_and_announcements() {
        assert_eq!(
            contest_key(&fixture("contest-match.json")).as_deref(),
            Some("Dummy2026")
        );
        assert_eq!(contest_key(&json!({"MatchKey": " "})), None);
        assert_eq!(entry_title_prefix("Dummy2026"), "Dummy2026+");
        assert_eq!(tag_request("Dummy2026"), json!({"TagName": "Dummy2026"}));
        assert_eq!(entries(&fixture("contest-tag.json")).unwrap(), (42, 17));
        assert!(entries(&json!({})).is_err());

        let a = announcements(&fixture("contest-forum.json")).unwrap();
        let ids: Vec<i64> = a.iter().map(|x| x.forum_id).collect();
        assert_eq!(ids, [3003, 3002, 3001], "newest first");
        assert_eq!(
            a[1].url,
            "https://m.divoom-gz.com/article.php?ArticleID=3002&Flag=0"
        );
        assert!(a[1].pinned && !a[0].pinned && !a[2].pinned);
        assert_eq!(a[0].title, "Dummy Contest 2025 Winners Announced");
        assert_eq!(a[0].date.as_deref(), Some("2001-09-09T01:46:42Z"));
        assert_eq!(forum_request()["EndNum"], ANNOUNCEMENTS);
    }
}
