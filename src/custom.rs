//! Custom pages: the panel's own playlists of pictures, kept by Divoom's
//! cloud per panel and played in order. docs/divoom-app.md, "Gallery and
//! playlists", has the commands and what was tried.

use crate::account::PF;
use pk_cli_core::CliError;
use serde::Serialize;
use serde_json::{json, Value};

use crate::community::{self, num, text};

/// Pages the app knows: `ClockType` 3 to 12 are custom pages 0 to 9
/// (`WifiChannelCustomConfigPanel`: the page is `ClockType` - 3).
pub const PAGES: u32 = 10;
const FIRST_TYPE: i64 = 3;

/// The times per item the app offers, in seconds; 0 plays each once.
pub const APP_SECONDS: [u32; 7] = [0, 3, 5, 10, 15, 30, 60];

/// A custom page and the face that shows it.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Page {
    /// 1-based, as the command line counts them: Custom 1 is page 1.
    pub page: u32,
    /// The app's 0-based `CustomPageIndex`.
    pub index: u32,
    pub face_id: i64,
    pub name: String,
    pub in_my_faces: bool,
}

/// Why an empty read of page 1 may not mean an empty page: Divoom answered
/// no items and 0 seconds for index 0 right after items were added and a
/// time set, while the panel played them (2026-12-10). Reads of other pages
/// answered what was written.
pub fn blind_read(p: &Page, items: usize, seconds: u32) -> Option<&'static str> {
    (p.index == 0 && items == 0 && seconds == 0).then_some(
        "Divoom's reads of page 1 have answered empty while it held items; it may not be empty",
    )
}

/// The 0-based index of a 1-based page.
pub fn page_index(page: u32) -> Result<u32, CliError> {
    if (1..=PAGES).contains(&page) {
        Ok(page - 1)
    } else {
        Err(CliError::Usage(format!(
            "a custom page is 1 to {PAGES} (Custom 1 is page 1)"
        )))
    }
}

fn page_of(face: &Value) -> Option<(u32, i64, String)> {
    let t = num(&face["ClockType"])?;
    let index = u32::try_from(t - FIRST_TYPE).ok().filter(|i| *i < PAGES)?;
    let id = num(&face["ClockId"]).filter(|id| *id > 0)?;
    Some((index, id, text(&face["ClockName"])))
}

/// The account's custom pages: those in My Faces (`mine`), then those in
/// the face store's first category (`store`) that My Faces lacks, as the
/// app finds the ids of Custom 1 to 3 there (`WifiChannelModel.f0`).
pub fn pages(mine: &[Value], store: &[Value]) -> Vec<Page> {
    let mut out: Vec<Page> = Vec::new();
    for (faces, in_my_faces) in [(mine, true), (store, false)] {
        for (index, face_id, name) in faces.iter().filter_map(page_of) {
            if !out.iter().any(|p| p.index == index) {
                out.push(Page {
                    page: index + 1,
                    index,
                    face_id,
                    name,
                    in_my_faces,
                });
            }
        }
    }
    out.sort_by_key(|p| p.index);
    out
}

pub fn find(pages: &[Page], page: u32) -> Result<&Page, CliError> {
    pages.iter().find(|p| p.page == page).ok_or_else(|| {
        CliError::NotFound(format!(
            "the account has no custom page {page} (`pixoo {PF} custom pages` lists them)"
        ))
    })
}

/// The fields every custom-page command carries besides `DeviceId`, as the
/// app sends them for a page that is not inside another face.
fn base(p: &Page) -> Value {
    json!({"ClockId": p.face_id, "ParentClockId": 0, "ParentItemId": "", "Language": "en"})
}

/// `Channel/GetCustomList` for a page.
pub fn list_request(p: &Page) -> Value {
    let mut v = base(p);
    v["CustomPageIndex"] = json!(p.index);
    v
}

/// `Channel/GetCustomGalleryTime` for a page: the app sends the page's
/// index as `CustomId`.
pub fn time_request(p: &Page) -> Value {
    let mut v = base(p);
    v["CustomId"] = json!(p.index);
    v
}

/// `Channel/CleanCustom`: empty the page.
pub fn clean_body(p: &Page) -> Value {
    list_request(p)
}

/// A post to put on a page: its FileId, and its gallery id and title when
/// it came from the gallery.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Picture {
    pub gallery_id: Option<i64>,
    pub file_id: String,
    pub title: String,
}

/// `Channel/SetCustom`: `custom_id` 0 appends; an existing slot's id
/// replaces that slot.
pub fn set_body(p: &Page, custom_id: i64, pic: &Picture) -> Value {
    let mut v = list_request(p);
    v["CustomId"] = json!(custom_id);
    v["FileId"] = json!(pic.file_id);
    v["GalleryId"] = json!(pic.gallery_id.unwrap_or(0));
    v["ImageName"] = json!(pic.title);
    v["SoundFileId"] = json!("");
    v
}

/// How a page plays.
#[derive(Debug, Clone, Copy, Serialize, PartialEq)]
pub struct Timing {
    /// Seconds per item; 0 plays each animation once through.
    pub seconds: u32,
    /// The "Display time" overlay.
    pub show_time: bool,
    pub sound: bool,
}

/// `Channel/GetCustomGalleryTime`'s answer.
pub fn timing(v: &Value) -> Result<Timing, CliError> {
    let seconds = num(&v["SingleGalleyTime"])
        .and_then(|s| u32::try_from(s).ok())
        .ok_or_else(|| {
            CliError::Upstream(
                "Divoom's Channel/GetCustomGalleryTime answered no SingleGalleyTime".into(),
            )
        })?;
    Ok(Timing {
        seconds,
        show_time: num(&v["GalleryShowTimeFlag"]) == Some(1),
        sound: num(&v["SoundOnOff"]) == Some(1),
    })
}

/// `Channel/SetCustomGalleryTime`, with the page's index as `CustomId`.
pub fn time_body(p: &Page, t: &Timing) -> Value {
    let mut v = time_request(p);
    v["SingleGalleyTime"] = json!(t.seconds);
    v["GalleryShowTimeFlag"] = json!(u8::from(t.show_time));
    v["SoundOnOff"] = json!(u8::from(t.sound));
    v
}

/// An item on a page.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Slot {
    pub custom_id: i64,
    pub file_id: String,
}

/// `Channel/GetCustomList`'s items in the order the page plays them,
/// leaving out any marked deleted (`IsDel` 1).
pub fn slots(v: &Value) -> Result<Vec<Slot>, CliError> {
    const C: &str = "Channel/GetCustomList";
    community::list(v, "CustomList", C)?
        .iter()
        .filter(|s| num(&s["IsDel"]) != Some(1))
        .map(|s| {
            Ok(Slot {
                custom_id: community::id(s, "CustomId", C)?,
                file_id: text(&s["FileId"]),
            })
        })
        .collect()
}

/// `Channel/SetCustom`'s slot id.
pub fn custom_id(v: &Value) -> Result<i64, CliError> {
    num(&v["CustomId"])
        .filter(|id| *id > 0)
        .ok_or_else(|| CliError::Upstream("Divoom's Channel/SetCustom answered no CustomId".into()))
}

/// What `custom sync` does to a page.
#[derive(Debug, Clone, Serialize, PartialEq)]
#[serde(tag = "action", rename_all = "snake_case")]
pub enum PageStep {
    Clear,
    Append {
        gallery_id: i64,
    },
    Time {
        seconds: u32,
        sound: bool,
        show_time: bool,
    },
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct PagePlan {
    pub page: u32,
    pub face_id: i64,
    /// The page's name on the account.
    pub name: String,
    /// `update` or `unchanged`.
    pub status: &'static str,
    pub steps: Vec<PageStep>,
    /// What the reader of the plan should know: a read that cannot be
    /// trusted, a name the page does not take.
    pub notes: Vec<String>,
}

/// What the file asks of a page.
#[derive(Debug, Clone, PartialEq)]
pub struct PageWant {
    pub seconds: u32,
    pub sound: bool,
    /// The "Display time" overlay; None keeps the page's own.
    pub show_time: Option<bool>,
    /// The file's name for the page, a label: pages are not renamed.
    pub name: Option<String>,
}

/// What makes page `p` play `want` (gallery ids and their FileIds, in
/// order) as `w` asks: the page is emptied and filled again when its FileIds
/// differ in any way, order included, since the panel plays a page in the
/// order its items were added. The "Display time" overlay stays as read
/// unless `w` gives it. A read of page 1 that may be blind (`blind_read`)
/// is not trusted: the page is filled and its time set whatever it answered,
/// and an overlay the file does not give is set off, which the plan says.
pub fn plan_page(
    p: &Page,
    have: &[Slot],
    now: &Timing,
    want: &[(i64, String)],
    w: &PageWant,
) -> PagePlan {
    let mut notes = Vec::new();
    let blind = blind_read(p, have.len(), now.seconds);
    if let Some(why) = blind {
        notes.push(format!(
            "{why}, so it is emptied and filled, and its time set, whatever it answered{}",
            if w.show_time.is_none() {
                "; the time overlay could not be read, so it is set off (\"show_time\" sets it)"
            } else {
                ""
            }
        ));
    }
    if let Some(label) = w.name.as_deref().filter(|n| n.trim() != p.name.trim()) {
        notes.push(format!(
            "the file calls it \"{label}\"; the page keeps its name \"{}\", as sync does not rename pages",
            p.name
        ));
    }
    let show_time = w.show_time.unwrap_or(blind.is_none() && now.show_time);
    let mut steps = Vec::new();
    let same = have.len() == want.len() && have.iter().zip(want).all(|(h, (_, f))| h.file_id == *f);
    if !same || (blind.is_some() && !want.is_empty()) {
        steps.push(PageStep::Clear);
        steps.extend(
            want.iter()
                .map(|(g, _)| PageStep::Append { gallery_id: *g }),
        );
    }
    let timing = Timing {
        seconds: w.seconds,
        sound: w.sound,
        show_time,
    };
    if blind.is_some() || *now != timing {
        steps.push(PageStep::Time {
            seconds: w.seconds,
            sound: w.sound,
            show_time,
        });
    }
    PagePlan {
        page: p.page,
        face_id: p.face_id,
        name: p.name.clone(),
        status: if steps.is_empty() {
            "unchanged"
        } else {
            "update"
        },
        steps,
        notes,
    }
}

/// Whether page `p`'s time settings, as read, may be blind: all zero on
/// page 1, which Divoom answered while they were set (`blind_read`).
pub fn blind_time(p: &Page, t: &Timing) -> bool {
    p.index == 0 && t.seconds == 0 && !t.sound && !t.show_time
}

/// The gallery ids of the account's posts by FileId, to name a page's items.
pub fn titled<'a>(
    slots: &[Slot],
    posts: &'a [community::Post],
) -> Vec<Option<&'a community::Post>> {
    slots
        .iter()
        .map(|s| posts.iter().find(|p| p.file_id == s.file_id))
        .collect()
}

/// The items forward, then back without repeating the two ends:
/// a, b, c, d plays a, b, c, d, c, b, and the loop goes from b to a, so it
/// never cuts from the last item straight to the first.
pub fn pingpong<T: Clone>(items: &[T]) -> Vec<T> {
    let mut out = items.to_vec();
    if items.len() > 2 {
        out.extend(items[1..items.len() - 1].iter().rev().cloned());
    }
    out
}

/// Whether `seconds` is one of the times the app offers.
pub fn app_offers(seconds: u32) -> bool {
    APP_SECONDS.contains(&seconds)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fixture(name: &str) -> Value {
        let p = format!("{}/tests/fixtures/{name}", env!("CARGO_MANIFEST_DIR"));
        serde_json::from_str(&std::fs::read_to_string(&p).unwrap()).unwrap()
    }

    fn all_pages() -> Vec<Page> {
        pages(
            fixture("custom-my-faces.json")["ClockList"]
                .as_array()
                .unwrap(),
            fixture("custom-store-pages.json")["ClockList"]
                .as_array()
                .unwrap(),
        )
    }

    #[test]
    fn pages_come_from_my_faces_then_the_store() {
        let p = all_pages();
        assert_eq!(p.len(), 3);
        assert_eq!(
            (p[0].page, p[0].index, p[0].face_id, p[0].in_my_faces),
            (1, 0, 1061, true)
        );
        assert_eq!(p[0].name, "Custom 1");
        assert_eq!(
            (p[2].page, p[2].face_id, p[2].in_my_faces),
            (3, 1065, false)
        );
        assert_eq!(find(&p, 2).unwrap().face_id, 1063);
        assert_eq!(find(&p, 4).unwrap_err().exit_code(), 4);
        // The cloud channel and the visualizer are not custom pages.
        assert!(p.iter().all(|p| ![1057, 1059].contains(&p.face_id)));
        // ClockType 12 is the last page; 13 is not one.
        let late = [
            json!({"ClockId": 7, "ClockType": 12}),
            json!({"ClockId": 8, "ClockType": 13}),
        ];
        assert_eq!(
            pages(&late, &[]).iter().map(|p| p.page).collect::<Vec<_>>(),
            vec![10]
        );
    }

    #[test]
    fn pages_are_counted_from_one() {
        assert_eq!(page_index(1).unwrap(), 0);
        assert_eq!(page_index(10).unwrap(), 9);
        for bad in [0, 11] {
            assert_eq!(page_index(bad).unwrap_err().exit_code(), 2);
        }
    }

    #[test]
    fn requests_carry_the_page_as_the_app_sends_it() {
        let p = all_pages()[2].clone();
        let list = list_request(&p);
        assert_eq!(
            (list["ClockId"].as_i64(), list["CustomPageIndex"].as_i64()),
            (Some(1065), Some(2))
        );
        assert_eq!(list["ParentItemId"], "");
        // The timing commands take the page's index as CustomId.
        assert_eq!(time_request(&p)["CustomId"], 2);
        let pic = Picture {
            gallery_id: Some(900001),
            file_id: "group1/M00/00/00/dummy-fileid".into(),
            title: "Dummy Scene".into(),
        };
        let set = set_body(&p, 0, &pic);
        assert_eq!(set["CustomId"], 0);
        assert_eq!(set["GalleryId"], 900001);
        assert_eq!(set["ImageName"], "Dummy Scene");
        assert_eq!(set["SoundFileId"], "");
        let file_only = Picture {
            gallery_id: None,
            file_id: "group1/M00/00/00/dummy-x".into(),
            title: String::new(),
        };
        assert_eq!(set_body(&p, 300001, &file_only)["GalleryId"], 0);
        let t = time_body(
            &p,
            &Timing {
                seconds: 10,
                show_time: true,
                sound: false,
            },
        );
        assert_eq!(
            (
                t["SingleGalleyTime"].as_i64(),
                t["GalleryShowTimeFlag"].as_i64(),
                t["SoundOnOff"].as_i64()
            ),
            (Some(10), Some(1), Some(0))
        );
    }

    #[test]
    fn answers_are_read() {
        let s = slots(&fixture("custom-list.json")).unwrap();
        assert_eq!(s.len(), 2, "the deleted one is left out");
        assert_eq!(s[0].custom_id, 300001);
        let t = timing(&fixture("custom-time.json")).unwrap();
        assert_eq!(
            t,
            Timing {
                seconds: 15,
                show_time: false,
                sound: true
            }
        );
        assert!(timing(&json!({})).is_err());
        assert!(slots(&json!({})).is_err());
        assert_eq!(custom_id(&json!({"CustomId": 300009})).unwrap(), 300009);
        assert_eq!(
            custom_id(&json!({"CustomId": 0})).unwrap_err().exit_code(),
            5
        );
    }

    fn asks(seconds: u32, sound: bool) -> PageWant {
        PageWant {
            seconds,
            sound,
            show_time: None,
            name: None,
        }
    }

    #[test]
    fn a_page_is_refilled_only_when_its_items_differ() {
        let p = all_pages()[0].clone();
        let have = slots(&fixture("custom-list.json")).unwrap();
        let now = timing(&fixture("custom-time.json")).unwrap();
        let same = [
            (900002, "group1/M00/00/00/dummy-fileid-2".to_string()),
            (900001, "group1/M00/00/00/dummy-fileid".to_string()),
        ];
        let plan = plan_page(&p, &have, &now, &same, &asks(15, true));
        assert_eq!((plan.status, plan.steps.len()), ("unchanged", 0));
        assert!(plan.notes.is_empty());
        // The same items in another order: the panel plays them in order.
        let swapped = [same[1].clone(), same[0].clone()];
        let plan = plan_page(&p, &have, &now, &swapped, &asks(30, false));
        assert_eq!(
            plan.steps,
            vec![
                PageStep::Clear,
                PageStep::Append { gallery_id: 900001 },
                PageStep::Append { gallery_id: 900002 },
                PageStep::Time {
                    seconds: 30,
                    sound: false,
                    show_time: false,
                },
            ]
        );
        assert_eq!(
            serde_json::to_value(&plan.steps[1]).unwrap(),
            json!({"action": "append", "gallery_id": 900001})
        );
        // Emptying a page.
        let plan = plan_page(&p, &have, &now, &[], &asks(15, true));
        assert_eq!(plan.steps, vec![PageStep::Clear]);
    }

    #[test]
    fn a_blind_read_of_page_1_is_not_trusted() {
        let all = all_pages();
        let first = find(&all, 1).unwrap();
        let zero = Timing {
            seconds: 0,
            show_time: false,
            sound: false,
        };
        assert!(blind_time(first, &zero));
        assert!(!blind_time(find(&all, 3).unwrap(), &zero));
        let want = [(900001, "group1/M00/00/00/dummy-fileid".to_string())];
        // Asked to play each once with no sound, as the blind read answers:
        // the page is filled and its time set all the same.
        let mut w = asks(0, false);
        w.name = Some("Evening".into());
        let plan = plan_page(first, &[], &zero, &want, &w);
        assert_eq!(
            plan.steps,
            vec![
                PageStep::Clear,
                PageStep::Append { gallery_id: 900001 },
                PageStep::Time {
                    seconds: 0,
                    sound: false,
                    show_time: false,
                },
            ]
        );
        assert_eq!(plan.notes.len(), 2);
        assert!(plan.notes[0].contains("set off"), "{}", plan.notes[0]);
        assert!(plan.notes[1].contains("\"Evening\""), "{}", plan.notes[1]);
        // The file's overlay is used as given.
        w.show_time = Some(true);
        let plan = plan_page(first, &[], &zero, &want, &w);
        assert!(plan.steps.contains(&PageStep::Time {
            seconds: 0,
            sound: false,
            show_time: true,
        }));
        assert!(!plan.notes[0].contains("set off"));
    }

    #[test]
    fn pingpong_goes_back_without_repeating_the_ends() {
        assert_eq!(pingpong(&[1, 2, 3, 4]), vec![1, 2, 3, 4, 3, 2]);
        assert_eq!(pingpong(&[1, 2, 3]), vec![1, 2, 3, 2]);
        assert_eq!(pingpong(&[1, 2]), vec![1, 2]);
        assert_eq!(pingpong(&[1]), vec![1]);
        assert!(pingpong::<i32>(&[]).is_empty());
        assert_eq!(pingpong(&(1..=12).collect::<Vec<_>>()).len(), 22);
    }

    #[test]
    fn an_empty_read_of_page_1_is_flagged() {
        let all = all_pages();
        let first = find(&all, 1).unwrap();
        let third = find(&all, 3).unwrap();
        assert!(blind_read(first, 0, 0).is_some());
        assert!(blind_read(first, 2, 0).is_none());
        assert!(blind_read(first, 0, 10).is_none());
        assert!(blind_read(third, 0, 0).is_none());
    }

    #[test]
    fn items_are_named_from_the_account_s_posts() {
        let have = slots(&fixture("custom-list.json")).unwrap();
        let posts = community::posts(&fixture("community-uploads.json")).unwrap();
        let named = titled(&have, &posts);
        assert_eq!(named[1].map(|p| p.gallery_id), Some(900001));
        assert!(named[0].is_none());
        assert!(app_offers(30) && !app_offers(20));
    }
}
