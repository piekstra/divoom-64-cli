//! Playlists on Divoom's cloud, as the signed-in account, and the sync file
//! that `playlist sync` and `custom sync` read. docs/divoom-app.md,
//! "Gallery and playlists", has the commands and what was tried.

use crate::account::PF;
use std::collections::{HashMap, HashSet};

use pk_cli_core::{CliError, Reason};
use serde::Serialize;
use serde_json::{json, Value};

use crate::community::{self, num, text, Post};

/// The longest name and description the app's boxes take
/// (`PlayListInfoFragment`: 32 and 200 characters).
pub const MAX_NAME: usize = 32;
pub const MAX_DESCRIPTION: usize = 200;

/// Entries read per request, and at most this many requests per list.
pub const PAGE: i64 = 100;
pub const PAGES: i64 = 10;

/// The `schema` of the file `playlist sync` and `custom sync` read.
pub const FILE_SCHEMA: &str = "pixoo-playlists/v1";

/// One of the account's playlists, from `Playlist/GetMyList`.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Playlist {
    pub play_id: i64,
    pub name: String,
    pub description: String,
    /// Hidden from others (`HideFlag` 1).
    pub hidden: bool,
    /// Divoom's own count, which can lag: after an item was removed and
    /// added again it stayed one short.
    pub count: Option<i64>,
    pub cover_file_id: Option<String>,
}

/// `Playlist/GetMyList` for one page. `GalleryId` 0: no post to mark.
pub fn list_request(start: i64, end: i64) -> Value {
    json!({"StartNum": start, "EndNum": end, "GalleryId": 0})
}

pub fn playlists(entries: &[Value]) -> Result<Vec<Playlist>, CliError> {
    const C: &str = "Playlist/GetMyList";
    entries
        .iter()
        .map(|p| {
            Ok(Playlist {
                play_id: community::id(p, "PlayId", C)?,
                name: text(&p["Name"]),
                description: text(&p["Describe"]),
                hidden: num(&p["HideFlag"]) == Some(1),
                count: num(&p["Count"]),
                cover_file_id: p["CoverFileId"]
                    .as_str()
                    .filter(|s| !s.is_empty())
                    .map(str::to_string),
            })
        })
        .collect()
}

/// `Playlist/GetMyImageList` for one page, as the app's playlist page sends
/// it (`PlayListInfoFragment`, `GetCloudBaseRequestV2`). Without `Version`
/// Divoom answered an empty list for `FileSize` 4, 31 or 64 (2026-12-10).
pub fn items_request(play_id: i64, user_id: i64, start: i64, end: i64) -> Value {
    json!({
        "PlayId": play_id,
        "TargetUserId": user_id,
        "StartNum": start,
        "EndNum": end,
        "FileSort": 1,
        "FileType": 5,
        "FileSize": 127,
        "Classify": 0,
        "RefreshIndex": 0,
        "Version": 19,
    })
}

/// Every entry of a paged list: `fetch` answers one page (1-based,
/// inclusive) and `key` holds its entries. Answers whether the last page
/// read was still full, so more may follow.
pub fn read_all(
    mut fetch: impl FnMut(i64, i64) -> Result<Value, CliError>,
    key: &str,
    command: &str,
) -> Result<(Vec<Value>, bool), CliError> {
    let mut out = Vec::new();
    for page in 0..PAGES {
        let v = fetch(page * PAGE + 1, (page + 1) * PAGE)?;
        let got = community::list(&v, key, command)?;
        let n = got.len() as i64;
        out.extend(got.iter().cloned());
        if n < PAGE {
            return Ok((out, false));
        }
    }
    Ok((out, true))
}

/// A post in a playlist.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Item {
    pub gallery_id: i64,
    pub title: String,
    pub file_id: String,
    /// Its author's name: other people's posts can be in a playlist.
    pub author: String,
    /// Posted by the signed-in account.
    pub own: bool,
    pub private: bool,
}

pub fn items(entries: &[Value], me: i64) -> Result<Vec<Item>, CliError> {
    const C: &str = "Playlist/GetMyImageList";
    entries
        .iter()
        .map(|p| {
            Ok(Item {
                gallery_id: community::id(p, "GalleryId", C)?,
                title: text(&p["FileName"]),
                file_id: text(&p["FileId"]),
                author: text(&p["UserName"]),
                own: num(&p["UserId"]) == Some(me),
                private: num(&p["PrivateFlag"]) == Some(1),
            })
        })
        .collect()
}

/// A playlist's name as the app takes it: words, at most 32 characters.
pub fn check_name(name: &str) -> Result<&str, CliError> {
    let n = name.trim();
    if n.is_empty() {
        return Err(CliError::Usage("a playlist needs a name".into()));
    }
    if n.chars().count() > MAX_NAME {
        return Err(CliError::Usage(format!(
            "\"{n}\" is {} characters; the app takes at most {MAX_NAME}",
            n.chars().count()
        )));
    }
    Ok(n)
}

pub fn check_description(d: &str) -> Result<&str, CliError> {
    let d = d.trim();
    if d.chars().count() > MAX_DESCRIPTION {
        return Err(CliError::Usage(format!(
            "the description is {} characters; the app takes at most {MAX_DESCRIPTION}",
            d.chars().count()
        )));
    }
    Ok(d)
}

/// A playlist, gallery post or page id from the command line.
pub fn check_id(id: i64, what: &str) -> Result<i64, CliError> {
    if id <= 0 {
        return Err(CliError::Usage(format!("{what} is a positive number")));
    }
    Ok(id)
}

pub fn find(lists: &[Playlist], play_id: i64) -> Result<&Playlist, CliError> {
    lists.iter().find(|p| p.play_id == play_id).ok_or_else(|| {
        CliError::NotFound(format!(
            "the account has no playlist {play_id} (`pixoo {PF} playlist list` lists them)"
        ))
    })
}

/// A post on the command line, for a cover or a custom page: a gallery id
/// (digits) or a FileId (`group1/M00/…`).
#[derive(Debug, Clone, PartialEq)]
pub enum Source {
    Gallery(i64),
    File(String),
}

pub fn parse_source(s: &str) -> Result<Source, CliError> {
    let s = s.trim();
    if !s.is_empty() && s.chars().all(|c| c.is_ascii_digit()) {
        let id: i64 = s
            .parse()
            .map_err(|_| CliError::Usage(format!("{s} is too large for a gallery id")))?;
        return check_id(id, "a gallery id").map(Source::Gallery);
    }
    if s.contains('/') && !s.chars().any(char::is_whitespace) {
        return Ok(Source::File(s.to_string()));
    }
    Err(CliError::Usage(format!(
        "`{s}` is neither a gallery id (`pixoo {PF} community posts`) nor a FileId (group1/M00/…)"
    ))
    .because(BAD_ITEM))
}

/// Remove duplicates, keeping the first of each; answers the ones dropped.
pub fn dedupe(ids: &[i64]) -> (Vec<i64>, Vec<i64>) {
    let mut seen = HashSet::new();
    let mut keep = Vec::new();
    let mut dropped = Vec::new();
    for id in ids {
        if seen.insert(*id) {
            keep.push(*id);
        } else {
            dropped.push(*id);
        }
    }
    (keep, dropped)
}

// --- The sync file -----------------------------------------------------------

/// An item in the sync file: a gallery id, or the title of one of the
/// account's own posts.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum ItemRef {
    Gallery(i64),
    Title(String),
}

#[derive(Debug, Clone, PartialEq)]
pub struct PlaylistSpec {
    pub name: String,
    pub description: String,
    pub hidden: bool,
    pub items: Vec<ItemRef>,
}

#[derive(Debug, Clone, PartialEq)]
pub struct PageSpec {
    /// 1-based, as the command line counts pages.
    pub page: u32,
    /// A label for the file's reader; the page keeps its own name.
    pub name: Option<String>,
    /// Seconds per item; 0 plays each animation once through.
    pub seconds: u32,
    pub sound: bool,
    /// The "Display time" overlay; when absent, sync keeps the page's own.
    pub show_time: Option<bool>,
    /// Play the items forward, then back without repeating the two ends
    /// (`custom::pingpong`), so the loop never cuts from the last to the first.
    pub pingpong: bool,
    pub items: Vec<ItemRef>,
}

#[derive(Debug, Clone, PartialEq, Default)]
pub struct SyncFile {
    pub playlists: Vec<PlaylistSpec>,
    pub custom_pages: Vec<PageSpec>,
}

/// `error.reason` of a playlist item that names no post. The message names a
/// command with `--profile`, and is not about the profile.
pub const BAD_ITEM: Reason = Reason::Provider("playlist_item_invalid");

/// The longest time per item `custom time` and the file take, in seconds.
pub const MAX_SECONDS: u32 = 3600;

fn usage(at: &str, why: &str) -> CliError {
    CliError::Usage(format!("{at}: {why}"))
}

fn keys(v: &Value, at: &str, allowed: &[&str], required: &[&str]) -> Result<(), CliError> {
    let m = v
        .as_object()
        .ok_or_else(|| usage(at, "expected an object"))?;
    if let Some(k) = m.keys().find(|k| !allowed.contains(&k.as_str())) {
        return Err(usage(
            at,
            &format!("unknown key \"{k}\" (allowed: {})", allowed.join(", ")),
        ));
    }
    if let Some(k) = required.iter().find(|k| !m.contains_key(**k)) {
        return Err(usage(at, &format!("\"{k}\" is missing")));
    }
    Ok(())
}

fn string<'a>(v: &'a Value, at: &str) -> Result<&'a str, CliError> {
    v.as_str().ok_or_else(|| usage(at, "expected a string"))
}

fn boolean(v: &Value, at: &str) -> Result<bool, CliError> {
    v.as_bool()
        .ok_or_else(|| usage(at, "expected true or false"))
}

fn item_refs(v: &Value, at: &str) -> Result<Vec<ItemRef>, CliError> {
    let list = v
        .as_array()
        .ok_or_else(|| usage(at, "expected a list of gallery ids or post titles"))?;
    list.iter()
        .enumerate()
        .map(|(i, x)| {
            let at = format!("{at}[{i}]");
            match x {
                Value::Number(n) => n
                    .as_i64()
                    .filter(|id| *id > 0)
                    .map(ItemRef::Gallery)
                    .ok_or_else(|| usage(&at, "a gallery id is a positive whole number")),
                Value::String(s) if !s.trim().is_empty() => Ok(ItemRef::Title(s.trim().into())),
                _ => Err(usage(
                    &at,
                    "expected a gallery id or the title of one of your posts",
                )),
            }
        })
        .collect()
}

/// Read a `pixoo-playlists/v1` file: its playlists and custom pages. Every
/// key is checked, both parts, so a mistake anywhere is found by either
/// command. `about` is a note for people and is ignored.
pub fn parse_file(text: &str) -> Result<SyncFile, CliError> {
    let v: Value = serde_json::from_str(text)
        .map_err(|e| CliError::Usage(format!("the file is not JSON: {e}")))?;
    keys(
        &v,
        "the file",
        &["schema", "playlists", "custom_pages", "about"],
        &["schema"],
    )?;
    if v["schema"] != FILE_SCHEMA {
        return Err(usage(
            "schema",
            &format!("expected \"{FILE_SCHEMA}\", not {}", v["schema"]),
        ));
    }
    let mut file = SyncFile::default();
    let mut names = HashSet::new();
    for (i, p) in entries(&v, "playlists")?.iter().enumerate() {
        let at = format!("playlists[{i}]");
        keys(
            p,
            &at,
            &["name", "description", "hidden", "items", "about"],
            &["name", "description", "hidden", "items"],
        )?;
        let name = check_name(string(&p["name"], &format!("{at}.name"))?)
            .map_err(|e| usage(&format!("{at}.name"), e.message()))?
            .to_string();
        if !names.insert(name.clone()) {
            return Err(usage(
                &format!("{at}.name"),
                &format!("\"{name}\" is named twice; playlists are matched by name"),
            ));
        }
        let description =
            check_description(string(&p["description"], &format!("{at}.description"))?)
                .map_err(|e| usage(&format!("{at}.description"), e.message()))?
                .to_string();
        let items = item_refs(&p["items"], &format!("{at}.items"))?;
        let mut seen = HashSet::new();
        if let Some(twice) = items.iter().find(|x| !seen.insert(*x)) {
            return Err(usage(
                &format!("{at}.items"),
                &format!(
                    "{} is listed twice; a playlist holds a post once",
                    describe_ref(twice)
                ),
            ));
        }
        file.playlists.push(PlaylistSpec {
            name,
            description,
            hidden: boolean(&p["hidden"], &format!("{at}.hidden"))?,
            items,
        });
    }
    let mut pages = HashSet::new();
    for (i, p) in entries(&v, "custom_pages")?.iter().enumerate() {
        let at = format!("custom_pages[{i}]");
        keys(
            p,
            &at,
            &[
                "page",
                "name",
                "seconds",
                "sound",
                "show_time",
                "pingpong",
                "items",
                "about",
            ],
            &["page", "seconds", "sound", "items"],
        )?;
        let page = p["page"]
            .as_u64()
            .filter(|n| (1..=u64::from(crate::custom::PAGES)).contains(n))
            .ok_or_else(|| {
                usage(
                    &format!("{at}.page"),
                    &format!("a page is 1 to {}", crate::custom::PAGES),
                )
            })? as u32;
        if !pages.insert(page) {
            return Err(usage(
                &format!("{at}.page"),
                &format!("page {page} is listed twice"),
            ));
        }
        let seconds = p["seconds"]
            .as_u64()
            .filter(|s| *s <= u64::from(MAX_SECONDS))
            .ok_or_else(|| {
                usage(
                    &format!("{at}.seconds"),
                    &format!("seconds per item, 0 (each plays once) to {MAX_SECONDS}"),
                )
            })? as u32;
        let name = match &p["name"] {
            Value::Null => None,
            n => Some(string(n, &format!("{at}.name"))?.to_string()),
        };
        let pingpong = match &p["pingpong"] {
            Value::Null => false,
            b => boolean(b, &format!("{at}.pingpong"))?,
        };
        let show_time = match &p["show_time"] {
            Value::Null => None,
            b => Some(boolean(b, &format!("{at}.show_time"))?),
        };
        file.custom_pages.push(PageSpec {
            page,
            name,
            seconds,
            sound: boolean(&p["sound"], &format!("{at}.sound"))?,
            show_time,
            pingpong,
            items: item_refs(&p["items"], &format!("{at}.items"))?,
        });
    }
    Ok(file)
}

fn entries<'a>(v: &'a Value, key: &str) -> Result<&'a [Value], CliError> {
    match &v[key] {
        Value::Null => Ok(&[]),
        Value::Array(a) => Ok(a),
        _ => Err(usage(key, "expected a list")),
    }
}

fn describe_ref(r: &ItemRef) -> String {
    match r {
        ItemRef::Gallery(id) => format!("gallery id {id}"),
        ItemRef::Title(t) => format!("\"{t}\""),
    }
}

/// The gallery ids of `items`, a title found among the account's `posts`.
/// A title no post has, or that several share, is an error naming them.
pub fn resolve(items: &[ItemRef], posts: &[Post], at: &str) -> Result<Vec<i64>, CliError> {
    items
        .iter()
        .map(|r| match r {
            ItemRef::Gallery(id) => Ok(*id),
            ItemRef::Title(t) => {
                let found: Vec<i64> = posts
                    .iter()
                    .filter(|p| p.title.trim() == t)
                    .map(|p| p.gallery_id)
                    .collect();
                match found.as_slice() {
                    [one] => Ok(*one),
                    [] => Err(CliError::NotFound(format!(
                        "{at}: none of your posts is titled \"{t}\" (`pixoo {PF} community posts` lists them)"
                    ))),
                    many => Err(CliError::Usage(format!(
                        "{at}: {} of your posts are titled \"{t}\" ({}); give the gallery id instead",
                        many.len(),
                        many.iter()
                            .map(i64::to_string)
                            .collect::<Vec<_>>()
                            .join(", ")
                    ))),
                }
            }
        })
        .collect()
}

/// Whether any item is a title, so the account's posts must be read.
pub fn has_titles(items: &[ItemRef]) -> bool {
    items.iter().any(|r| matches!(r, ItemRef::Title(_)))
}

// --- The sync plan -----------------------------------------------------------

/// One change `playlist sync` makes, in the order it makes them.
#[derive(Debug, Clone, Serialize, PartialEq)]
#[serde(tag = "action", rename_all = "snake_case")]
pub enum Step {
    Create {
        name: String,
    },
    Hide,
    Unhide,
    Describe {
        description: String,
    },
    Remove {
        gallery_id: i64,
    },
    Add {
        gallery_id: i64,
    },
    /// The cover becomes this post's picture, as the app sets it to the
    /// first post added to a playlist without one.
    Cover {
        gallery_id: i64,
    },
    Delete,
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct PlaylistPlan {
    pub name: String,
    /// None until a new playlist is made.
    pub play_id: Option<i64>,
    /// `create`, `update`, `unchanged`, `delete`, or `keep` (on the account,
    /// not in the file, and kept without --prune).
    pub status: &'static str,
    pub steps: Vec<Step>,
}

/// One of the account's playlists as it stands: its posts and their FileIds.
#[derive(Debug, Clone)]
pub struct Current {
    pub list: Playlist,
    pub items: Vec<(i64, String)>,
}

/// What makes the account's playlists match the file's: `wanted` is each
/// playlist of the file with its posts resolved to gallery ids, in the
/// file's order. Playlists are matched by name; one the file names that the
/// account has twice is an error, since either could be meant.
pub fn plan(
    wanted: &[(PlaylistSpec, Vec<i64>)],
    current: &[Current],
    prune: bool,
) -> Result<Vec<PlaylistPlan>, CliError> {
    let mut by_name: HashMap<&str, Vec<&Current>> = HashMap::new();
    for c in current {
        by_name.entry(c.list.name.trim()).or_default().push(c);
    }
    let mut out = Vec::new();
    for (spec, ids) in wanted {
        let found = by_name.get(spec.name.as_str()).cloned().unwrap_or_default();
        let mut steps = Vec::new();
        match found.as_slice() {
            [] => {
                steps.push(Step::Create {
                    name: spec.name.clone(),
                });
                if spec.hidden {
                    steps.push(Step::Hide);
                }
                if !spec.description.is_empty() {
                    steps.push(Step::Describe {
                        description: spec.description.clone(),
                    });
                }
                steps.extend(ids.iter().map(|g| Step::Add { gallery_id: *g }));
                if let Some(first) = ids.first() {
                    steps.push(Step::Cover { gallery_id: *first });
                }
                out.push(PlaylistPlan {
                    name: spec.name.clone(),
                    play_id: None,
                    status: "create",
                    steps,
                });
            }
            [c] => {
                if c.list.hidden != spec.hidden {
                    steps.push(if spec.hidden { Step::Hide } else { Step::Unhide });
                }
                if c.list.description.trim() != spec.description {
                    steps.push(Step::Describe {
                        description: spec.description.clone(),
                    });
                }
                let have: HashSet<i64> = c.items.iter().map(|(g, _)| *g).collect();
                let want: HashSet<i64> = ids.iter().copied().collect();
                steps.extend(
                    c.items
                        .iter()
                        .filter(|(g, _)| !want.contains(g))
                        .map(|(g, _)| Step::Remove { gallery_id: *g }),
                );
                steps.extend(
                    ids.iter()
                        .filter(|g| !have.contains(g))
                        .map(|g| Step::Add { gallery_id: *g }),
                );
                // The cover is kept while it is the picture of a post that
                // stays; otherwise it becomes the first post's.
                let cover_stays = c.list.cover_file_id.as_deref().is_some_and(|cover| {
                    c.items
                        .iter()
                        .any(|(g, f)| f == cover && want.contains(g))
                });
                if let (false, Some(first)) = (cover_stays, ids.first()) {
                    steps.push(Step::Cover { gallery_id: *first });
                }
                out.push(PlaylistPlan {
                    name: spec.name.clone(),
                    play_id: Some(c.list.play_id),
                    status: if steps.is_empty() {
                        "unchanged"
                    } else {
                        "update"
                    },
                    steps,
                });
            }
            many => {
                return Err(CliError::Usage(format!(
                    "the account has {} playlists named \"{}\" ({}); rename or delete all but one first",
                    many.len(),
                    spec.name,
                    many.iter()
                        .map(|c| c.list.play_id.to_string())
                        .collect::<Vec<_>>()
                        .join(", ")
                )))
            }
        }
    }
    let named: HashSet<&str> = wanted.iter().map(|(s, _)| s.name.as_str()).collect();
    for c in current
        .iter()
        .filter(|c| !named.contains(c.list.name.trim()))
    {
        out.push(PlaylistPlan {
            name: c.list.name.clone(),
            play_id: Some(c.list.play_id),
            status: if prune { "delete" } else { "keep" },
            steps: if prune { vec![Step::Delete] } else { vec![] },
        });
    }
    Ok(out)
}

/// The count of steps in a plan.
pub fn changes(plan: &[PlaylistPlan]) -> usize {
    plan.iter().map(|p| p.steps.len()).sum()
}

// --- Request bodies ----------------------------------------------------------

pub fn new_body(name: &str) -> Value {
    json!({"Name": name})
}

pub fn hide_body(play_id: i64, hidden: bool) -> Value {
    json!({"PlayId": play_id, "Hide": u8::from(hidden)})
}

pub fn add_body(play_id: i64, gallery_id: i64) -> Value {
    json!({"PlayId": play_id, "GalleryId": gallery_id})
}

pub fn remove_body(play_id: i64, gallery_id: i64) -> Value {
    json!({"PlayId": play_id, "GalleryId": gallery_id})
}

pub fn rename_body(play_id: i64, name: &str) -> Value {
    json!({"PlayId": play_id, "Name": name})
}

pub fn describe_body(play_id: i64, description: &str) -> Value {
    json!({"PlayId": play_id, "Describe": description})
}

pub fn cover_body(play_id: i64, file_id: &str) -> Value {
    json!({"PlayId": play_id, "CoverFileId": file_id})
}

pub fn delete_body(play_id: i64) -> Value {
    json!({"PlayId": play_id})
}

pub fn play_body(play_id: i64, device_id: i64) -> Value {
    json!({"PlayId": play_id, "DeviceId": device_id})
}

/// How long the panel shows each item of a playlist it plays. It is the
/// panel's setting for the cloud channel (`Channel/SetSubscribeGalleryTime`),
/// and stays until changed.
#[derive(Debug, Clone, Copy, Serialize, PartialEq)]
pub struct PlayTiming {
    /// Seconds per item; 0 plays each once through.
    pub seconds: u32,
    /// The "Display time" overlay.
    pub show_time: bool,
}

pub fn timing_request() -> Value {
    json!({"Language": "en"})
}

/// `Channel/GetSubscribeGalleryTime`'s answer.
pub fn play_timing(v: &Value) -> Result<PlayTiming, CliError> {
    let seconds = num(&v["SingleGalleyTime"])
        .and_then(|s| u32::try_from(s).ok())
        .ok_or_else(|| {
            CliError::Upstream(
                "Divoom's Channel/GetSubscribeGalleryTime answered no SingleGalleyTime".into(),
            )
        })?;
    Ok(PlayTiming {
        seconds,
        show_time: num(&v["GalleryShowTimeFlag"]) == Some(1),
    })
}

/// `Channel/SetSubscribeGalleryTime`.
pub fn timing_body(t: &PlayTiming) -> Value {
    json!({
        "SingleGalleyTime": t.seconds,
        "GalleryShowTimeFlag": u8::from(t.show_time),
        "Language": "en",
    })
}

/// `Playlist/NewList`'s new id.
pub fn new_id(v: &Value) -> Result<i64, CliError> {
    num(&v["PlayId"])
        .filter(|id| *id > 0)
        .ok_or_else(|| CliError::Upstream("Divoom's Playlist/NewList answered no PlayId".into()))
}

/// `Playlist/AddImageToList`: whether it was added (`AddFlag` 1) or was
/// already there (0).
pub fn added(v: &Value) -> Result<bool, CliError> {
    match num(&v["AddFlag"]) {
        Some(1) => Ok(true),
        Some(0) => Ok(false),
        _ => Err(CliError::Upstream(
            "Divoom's Playlist/AddImageToList answered no AddFlag".into(),
        )),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fixture(name: &str) -> Value {
        let p = format!("{}/tests/fixtures/{name}", env!("CARGO_MANIFEST_DIR"));
        serde_json::from_str(&std::fs::read_to_string(&p).unwrap()).unwrap()
    }

    fn post(gallery_id: i64, title: &str) -> Post {
        Post {
            gallery_id,
            title: title.into(),
            likes: 0,
            comments: 0,
            views: 0,
            private: false,
            file_id: format!("group1/M00/00/00/dummy-{gallery_id}"),
            posted: None,
        }
    }

    fn current(play_id: i64, name: &str, hidden: bool, items: &[i64]) -> Current {
        Current {
            list: Playlist {
                play_id,
                name: name.into(),
                description: String::new(),
                hidden,
                count: Some(items.len() as i64),
                cover_file_id: items.first().map(|g| format!("group1/M00/00/00/dummy-{g}")),
            },
            items: items
                .iter()
                .map(|g| (*g, format!("group1/M00/00/00/dummy-{g}")))
                .collect(),
        }
    }

    fn spec(name: &str, hidden: bool, items: &[i64]) -> (PlaylistSpec, Vec<i64>) {
        (
            PlaylistSpec {
                name: name.into(),
                description: String::new(),
                hidden,
                items: items.iter().map(|g| ItemRef::Gallery(*g)).collect(),
            },
            items.to_vec(),
        )
    }

    #[test]
    fn the_account_s_playlists_are_read() {
        let v = fixture("playlist-my-list.json");
        let lists = playlists(v["PlayList"].as_array().unwrap()).unwrap();
        assert_eq!(lists.len(), 2);
        assert_eq!(lists[0].play_id, 200001);
        assert!(lists[0].hidden && !lists[1].hidden);
        assert_eq!(lists[0].count, Some(3));
        assert_eq!(lists[1].cover_file_id, None);
        assert_eq!(lists[0].description, "A dummy description");
        assert!(find(&lists, 200002).is_ok());
        assert_eq!(find(&lists, 5).unwrap_err().exit_code(), 4);
    }

    #[test]
    fn items_are_read_with_the_fields_the_app_sends() {
        let r = items_request(200001, 100000003, 1, 100);
        // Without Version, Divoom answered an empty list for FileSize 4.
        assert_eq!(r["Version"], 19);
        assert_eq!(r["FileSize"], 127);
        assert_eq!(r["TargetUserId"], 100000003);
        let v = fixture("playlist-items.json");
        let got = items(v["FileList"].as_array().unwrap(), 100000003).unwrap();
        assert_eq!(got.len(), 3);
        assert_eq!(got[0].gallery_id, 900001);
        assert!(got[0].own && !got[2].own);
        assert_eq!(got[2].author, "viewer-12");
        assert_eq!(got[1].file_id, "group1/M00/00/00/dummy-fileid-2");
    }

    #[test]
    fn a_list_is_read_page_by_page() {
        let mut asked = Vec::new();
        let (all, cut) = read_all(
            |s, e| {
                asked.push((s, e));
                let n = if s == 1 { 100 } else { 7 };
                Ok(json!({"PlayList": vec![json!({}); n]}))
            },
            "PlayList",
            "Playlist/GetMyList",
        )
        .unwrap();
        assert_eq!((all.len(), cut), (107, false));
        assert_eq!(asked, vec![(1, 100), (101, 200)]);
        let (all, cut) = read_all(
            |_, _| Ok(json!({"PlayList": vec![json!({}); 100]})),
            "PlayList",
            "x",
        )
        .unwrap();
        assert_eq!((all.len(), cut), (1000, true));
        assert_eq!(
            read_all(|_, _| Ok(json!({})), "PlayList", "x")
                .unwrap_err()
                .exit_code(),
            5
        );
    }

    #[test]
    fn names_descriptions_and_sources_are_checked() {
        assert_eq!(check_name("  Winter  ").unwrap(), "Winter");
        assert!(check_name(&"x".repeat(32)).is_ok());
        for bad in ["", "   ", &"x".repeat(33)] {
            assert_eq!(check_name(bad).unwrap_err().exit_code(), 2);
        }
        assert!(check_description(&"x".repeat(200)).is_ok());
        assert_eq!(
            check_description(&"x".repeat(201)).unwrap_err().exit_code(),
            2
        );
        assert_eq!(parse_source("900001").unwrap(), Source::Gallery(900001));
        assert_eq!(
            parse_source("group1/M00/00/00/dummy-fileid").unwrap(),
            Source::File("group1/M00/00/00/dummy-fileid".into())
        );
        for bad in ["0", "abc", "", "a b/c", &"9".repeat(20)] {
            assert_eq!(parse_source(bad).unwrap_err().exit_code(), 2, "{bad}");
        }
        assert_eq!(parse_source("abc").unwrap_err().reason(), Some(BAD_ITEM));
        assert_eq!(dedupe(&[3, 1, 3, 2, 1]), (vec![3, 1, 2], vec![3, 1]));
    }

    #[test]
    fn the_sync_file_is_read_strictly() {
        let f = parse_file(
            &std::fs::read_to_string(format!(
                "{}/tests/fixtures/playlists-sync.json",
                env!("CARGO_MANIFEST_DIR")
            ))
            .unwrap(),
        )
        .unwrap();
        assert_eq!(f.playlists.len(), 2);
        assert_eq!(f.playlists[0].name, "Winter Nights");
        assert!(!f.playlists[0].hidden);
        assert_eq!(
            f.playlists[0].items,
            vec![
                ItemRef::Gallery(900001),
                ItemRef::Title("Dummy Lake".into()),
                ItemRef::Gallery(900003)
            ]
        );
        assert_eq!(f.custom_pages.len(), 1);
        let p = &f.custom_pages[0];
        assert_eq!(
            (p.page, p.seconds, p.sound, p.pingpong),
            (1, 30, false, true)
        );
        assert_eq!(p.name.as_deref(), Some("Dawn to Dark"));

        let ok = |pl: Value, cp: Value| {
            json!({"schema": FILE_SCHEMA, "playlists": pl, "custom_pages": cp}).to_string()
        };
        let pl = |extra: Value| {
            let mut p = json!({"name": "A", "description": "", "hidden": false, "items": [900001]});
            for (k, v) in extra.as_object().unwrap() {
                p[k] = v.clone();
            }
            json!([p])
        };
        assert!(parse_file(&ok(pl(json!({"about": "a note"})), json!([]))).is_ok());
        assert!(parse_file(&json!({"schema": FILE_SCHEMA}).to_string())
            .unwrap()
            .playlists
            .is_empty());
        for (bad, says) in [
            (
                json!({"schema": FILE_SCHEMA, "extra": 1}).to_string(),
                "\"extra\"",
            ),
            (
                json!({"schema": "pixoo-playlists/v2"}).to_string(),
                "schema",
            ),
            (
                json!({"playlists": []}).to_string(),
                "\"schema\" is missing",
            ),
            ("not json".to_string(), "not JSON"),
            (
                ok(pl(json!({"shuffle": true})), json!([])),
                "playlists[0]: unknown key \"shuffle\"",
            ),
            (
                ok(pl(json!({"hidden": "no"})), json!([])),
                "playlists[0].hidden",
            ),
            (ok(pl(json!({"name": ""})), json!([])), "playlists[0].name"),
            (
                ok(pl(json!({"items": [0]})), json!([])),
                "playlists[0].items[0]",
            ),
            (
                ok(pl(json!({"items": [1.5]})), json!([])),
                "playlists[0].items[0]",
            ),
            (
                ok(pl(json!({"items": [900001, 900001]})), json!([])),
                "listed twice",
            ),
            (
                ok(pl(json!({"items": ["Lake", "Lake"]})), json!([])),
                "listed twice",
            ),
            (
                ok(
                    json!([{"name": "A", "description": "", "hidden": false, "items": []},
                           {"name": " A ", "description": "", "hidden": true, "items": []}]),
                    json!([]),
                ),
                "named twice",
            ),
            (
                ok(
                    json!([{"name": "A", "hidden": false, "items": []}]),
                    json!([]),
                ),
                "\"description\" is missing",
            ),
            (
                ok(
                    json!([]),
                    json!([{"page": 0, "seconds": 3, "sound": false, "items": []}]),
                ),
                "custom_pages[0].page",
            ),
            (
                ok(
                    json!([]),
                    json!([{"page": 1, "seconds": 3601, "sound": false, "items": []}]),
                ),
                "custom_pages[0].seconds",
            ),
            (
                ok(
                    json!([]),
                    json!([{"page": 1, "seconds": 3, "sound": false, "items": [], "loop": 1}]),
                ),
                "unknown key \"loop\"",
            ),
            (
                ok(
                    json!([]),
                    json!([{"page": 1, "seconds": 3, "sound": false, "pingpong": 1, "items": []}]),
                ),
                "custom_pages[0].pingpong",
            ),
            (
                ok(
                    json!([]),
                    json!([{"page": 1, "seconds": 3, "sound": false, "show_time": "on", "items": []}]),
                ),
                "custom_pages[0].show_time",
            ),
            (
                ok(
                    json!([]),
                    json!([{"page": 2, "seconds": 3, "sound": false, "items": []},
                           {"page": 2, "seconds": 5, "sound": true, "items": []}]),
                ),
                "page 2 is listed twice",
            ),
        ] {
            let e = parse_file(&bad).unwrap_err();
            assert_eq!(e.exit_code(), 2, "{bad}");
            assert!(e.message().contains(says), "{bad}: {}", e.message());
        }
        // A page may show a post twice; a playlist may not hold it twice.
        // Without "pingpong" a page plays straight through.
        let f = parse_file(&ok(
            json!([]),
            json!([{"page": 1, "seconds": 0, "sound": true, "items": [900001, 900001]}]),
        ))
        .unwrap();
        assert!(!f.custom_pages[0].pingpong);
        assert_eq!(f.custom_pages[0].show_time, None);
        // A note for the reader may sit at the top of the file, and a page
        // may say its overlay.
        let f = parse_file(
            &json!({
                "schema": FILE_SCHEMA,
                "about": "a note",
                "custom_pages": [{"page": 2, "seconds": 5, "sound": false, "show_time": true, "items": []}],
            })
            .to_string(),
        )
        .unwrap();
        assert_eq!(f.custom_pages[0].show_time, Some(true));
    }

    #[test]
    fn titles_resolve_to_one_post_or_say_why_not() {
        let posts = [
            post(900001, "Dummy Scene"),
            post(900002, "Dummy Lake"),
            post(900003, "Twin"),
            post(900004, "Twin"),
        ];
        let got = resolve(
            &[
                ItemRef::Title("Dummy Lake".into()),
                ItemRef::Gallery(900009),
            ],
            &posts,
            "playlists[0]",
        )
        .unwrap();
        assert_eq!(got, vec![900002, 900009]);
        let e = resolve(&[ItemRef::Title("Twin".into())], &posts, "playlists[1]").unwrap_err();
        assert_eq!(e.exit_code(), 2);
        assert!(e.message().contains("900003, 900004"), "{}", e.message());
        let e = resolve(&[ItemRef::Title("Nope".into())], &posts, "x").unwrap_err();
        assert_eq!(e.exit_code(), 4);
        assert!(has_titles(&[
            ItemRef::Gallery(1),
            ItemRef::Title("a".into())
        ]));
        assert!(!has_titles(&[ItemRef::Gallery(1)]));
    }

    #[test]
    fn a_new_playlist_is_made_whole() {
        let mut s = spec("New", true, &[900003, 900001]);
        s.0.description = "About it".into();
        let p = plan(&[s], &[], false).unwrap();
        assert_eq!(p[0].status, "create");
        assert_eq!(
            p[0].steps,
            vec![
                Step::Create { name: "New".into() },
                Step::Hide,
                Step::Describe {
                    description: "About it".into()
                },
                Step::Add { gallery_id: 900003 },
                Step::Add { gallery_id: 900001 },
                Step::Cover { gallery_id: 900003 },
            ]
        );
        assert_eq!(changes(&p), 6);
        let doc = serde_json::to_value(&p[0]).unwrap();
        assert_eq!(
            doc["steps"][3],
            json!({"action": "add", "gallery_id": 900003})
        );
        assert_eq!(doc["play_id"], Value::Null);
    }

    #[test]
    fn an_existing_playlist_changes_only_what_differs() {
        let have = [
            current(200001, "Same", false, &[900001, 900002]),
            current(200002, "Changed", false, &[900001, 900002, 900003]),
            current(200003, "Other", false, &[]),
        ];
        let mut changed = spec("Changed", true, &[900004, 900002]);
        changed.0.description = "New words".into();
        let p = plan(
            &[spec("Same", false, &[900001, 900002]), changed],
            &have,
            false,
        )
        .unwrap();
        assert_eq!((p[0].status, p[0].steps.len()), ("unchanged", 0));
        assert_eq!(p[1].status, "update");
        assert_eq!(p[1].play_id, Some(200002));
        assert_eq!(
            p[1].steps,
            vec![
                Step::Hide,
                Step::Describe {
                    description: "New words".into()
                },
                Step::Remove { gallery_id: 900001 },
                Step::Remove { gallery_id: 900003 },
                Step::Add { gallery_id: 900004 },
                // The cover was 900001's picture, which leaves.
                Step::Cover { gallery_id: 900004 },
            ]
        );
        // Not in the file: kept, or deleted with --prune.
        assert_eq!((p[2].name.as_str(), p[2].status), ("Other", "keep"));
        assert!(p[2].steps.is_empty());
        let pruned = plan(&[], &have, true).unwrap();
        assert!(pruned
            .iter()
            .all(|p| p.status == "delete" && p.steps == vec![Step::Delete]));
        // Unhiding is a change too.
        let p = plan(
            &[spec("Same", false, &[900001, 900002])],
            &[current(200001, "Same", true, &[900001, 900002])],
            false,
        )
        .unwrap();
        assert_eq!(p[0].steps, vec![Step::Unhide]);
    }

    #[test]
    fn a_name_the_account_has_twice_is_not_guessed() {
        let have = [
            current(200001, "Twin", false, &[]),
            current(200002, "Twin", false, &[]),
        ];
        let e = plan(&[spec("Twin", false, &[])], &have, false).unwrap_err();
        assert_eq!(e.exit_code(), 2);
        assert!(e.message().contains("200001, 200002"), "{}", e.message());
        // Named by neither: both are kept.
        assert_eq!(plan(&[], &have, false).unwrap().len(), 2);
    }

    #[test]
    fn answers_are_read_by_their_fields() {
        assert_eq!(new_id(&json!({"PlayId": 200009})).unwrap(), 200009);
        assert_eq!(new_id(&json!({})).unwrap_err().exit_code(), 5);
        assert!(added(&json!({"AddFlag": 1})).unwrap());
        assert!(!added(&json!({"AddFlag": 0})).unwrap());
        assert!(added(&json!({})).is_err());
        assert_eq!(hide_body(7, true), json!({"PlayId": 7, "Hide": 1}));
        assert_eq!(hide_body(7, false)["Hide"], 0);
        assert_eq!(play_body(7, 100000001)["DeviceId"], 100000001);
    }

    #[test]
    fn the_time_per_item_is_read_and_set() {
        let t = play_timing(&fixture("playlist-time.json")).unwrap();
        assert_eq!(
            t,
            PlayTiming {
                seconds: 0,
                show_time: false
            }
        );
        assert!(play_timing(&json!({})).is_err());
        let b = timing_body(&PlayTiming {
            seconds: 30,
            show_time: true,
        });
        assert_eq!(
            (
                b["SingleGalleyTime"].as_i64(),
                b["GalleryShowTimeFlag"].as_i64()
            ),
            (Some(30), Some(1))
        );
    }
}
