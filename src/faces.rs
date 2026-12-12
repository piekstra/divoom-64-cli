//! Clock faces on Divoom's cloud, as the signed-in account: the store, My
//! Faces, a face's settings form, and sharing it. docs/divoom-app.md,
//! "Clock faces", has the commands and what was tried.

use pk_cli_core::CliError;
use serde_json::{json, Value};

use crate::gallery::{self, Session};
use crate::render::color;

/// The two parts of a settings form, in the order `GetClockConfig` answers them.
const PARTS: [&str; 2] = ["ItemList", "ItemList2"];

/// `ItemType` of a weekday item, whose seven values the app rotates before
/// sharing (`WifiChannelClockSettingEnum.WEEK`).
const WEEKDAY: i64 = 28;

/// How [`pick_device`] chose the panel.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Pick {
    /// Divoom lists it at the configured address.
    Address,
    /// The account has no other.
    Only,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Picked {
    pub id: i64,
    pub how: Pick,
}

/// The fields that show face `id` on panel `device` through Divoom's cloud
/// (`Channel/SetClockSelectId`), for a panel that does not answer on the
/// LAN. docs/divoom-app.md, "Clock faces", has what was tried.
pub fn select_body(device: i64, id: u32) -> Value {
    json!({"DeviceId": device, "ClockId": id})
}

/// The panel's `DeviceId` from `Device/GetListV2`: the panel Divoom lists at
/// `ip`, or the account's only panel.
pub fn pick_device(list: &Value, ip: Option<&str>) -> Result<Picked, CliError> {
    let panels: Vec<&Value> = list["DeviceList"]
        .as_array()
        .map(|a| a.iter().collect())
        .unwrap_or_default();
    let id = |d: &Value| {
        d["DeviceId"]
            .as_i64()
            .filter(|id| *id > 0)
            .ok_or_else(|| CliError::Upstream("Divoom listed a panel without a DeviceId".into()))
    };
    if let Some(ip) = ip {
        if let Some(d) = panels.iter().find(|d| d["DevicePrivateIP"] == ip) {
            return Ok(Picked {
                id: id(d)?,
                how: Pick::Address,
            });
        }
    }
    match panels.as_slice() {
        [] => Err(CliError::NotFound(
            "the Divoom account has no panel; add it in the Divoom app first".into(),
        )),
        [only] => Ok(Picked {
            id: id(only)?,
            how: Pick::Only,
        }),
        many => {
            let listed: Vec<String> = many
                .iter()
                .map(|d| {
                    format!(
                        "{} ({}, {})",
                        d["DeviceId"],
                        d["DeviceName"].as_str().unwrap_or("?"),
                        d["DevicePrivateIP"].as_str().unwrap_or("no address")
                    )
                })
                .collect();
            Err(CliError::Usage(format!(
                "the Divoom account has {} panels and lists none at {}; pass --device-id with one of: {}",
                many.len(),
                ip.unwrap_or("the configured address"),
                listed.join(", ")
            )))
        }
    }
}

/// The account's panel: [`pick_device`] over `Device/GetListV2`.
pub fn device_id(session: &Session, ip: Option<&str>) -> Result<Picked, CliError> {
    pick_device(&gallery::call(session, "Device/GetListV2", &json!({}))?, ip)
}

/// What `face share` asks before sending: the face, its name, and which
/// items the shared copy changes.
pub fn share_question(id: u32, name: &str, changes: &[Change]) -> String {
    let changed = if changes.is_empty() {
        String::new()
    } else {
        format!(
            ", with {} changed,",
            changes
                .iter()
                .map(|c| c.item.as_str())
                .collect::<Vec<_>>()
                .join(", ")
        )
    };
    format!(
        "Share your settings of face {id}{changed} as \"{}\" with Divoom's face store? Divoom reviews them before listing them.",
        name.trim()
    )
}

/// One `ITEM=VALUE` from the command line.
#[derive(Debug, Clone, PartialEq)]
pub struct Change {
    pub item: String,
    pub value: String,
}

pub fn parse_change(s: &str) -> Result<Change, CliError> {
    match s.split_once('=') {
        Some((item, value)) if !item.trim().is_empty() => Ok(Change {
            item: item.trim().to_string(),
            value: value.to_string(),
        }),
        _ => Err(CliError::Usage(format!(
            "`{s}` is not ITEM=VALUE, such as HourColor=#ffe9c4 (`pixoo --profile <NAME> face settings <id>` lists the items)"
        ))),
    }
}

/// What a change did: the item, its type, and its value before and after.
#[derive(Debug, Clone, PartialEq, serde::Serialize)]
pub struct Changed {
    pub item: String,
    pub item_type: i64,
    pub before: String,
    pub after: String,
}

/// The kind of value an `ItemType` holds (docs/divoom-app.md, "What a face's
/// settings look like"), or None for a type this module cannot set.
pub fn kind(item_type: i64) -> Option<&'static str> {
    Some(match item_type {
        0 => "text",
        1 => "number",
        2 => "switch",
        8 => "font",
        12 => "picture",
        21 => "animation",
        24 => "colour",
        _ => return None,
    })
}

fn item_mut<'a>(form: &'a mut Value, id: &str) -> Option<&'a mut Value> {
    let [first, second] = PARTS;
    let in_first = form[first]
        .as_array()
        .is_some_and(|a| a.iter().any(|i| i["ItemId"] == id));
    let part = if in_first { first } else { second };
    form[part]
        .as_array_mut()?
        .iter_mut()
        .find(|i| i["ItemId"] == id)
}

/// Every item of a form, both parts.
pub fn items(form: &Value) -> impl Iterator<Item = &Value> {
    PARTS.iter().filter_map(|p| form[*p].as_array()).flatten()
}

/// Apply changes to a `GetClockConfig` form, checking each value against its
/// item's type. A font item's `ItemValueName` is left for the caller to fill
/// ([`font_name`]); a picture's or animation's repeats its FileId, as the app
/// sends it.
pub fn apply(form: &mut Value, changes: &[Change]) -> Result<Vec<Changed>, CliError> {
    let mut out = Vec::new();
    for c in changes {
        let item = item_mut(form, &c.item).ok_or_else(|| {
            CliError::Usage(format!(
                "this face has no item `{}` (`pixoo --profile <NAME> face settings <id>` lists them)",
                c.item
            ))
        })?;
        let item_type = item["ItemType"].as_i64().unwrap_or(-1);
        let v = c.value.trim();
        let value = match kind(item_type) {
            Some("text") => c.value.clone(),
            Some("number") | Some("font") => {
                v.parse::<i64>().map(|n| n.to_string()).map_err(|_| {
                    CliError::Usage(format!("{} takes a whole number, not `{v}`", c.item))
                })?
            }
            Some("switch") => match v {
                "1" | "on" => "1".to_string(),
                "0" | "off" => "0".to_string(),
                _ => {
                    return Err(CliError::Usage(format!(
                        "{} is a switch: 1 or on, 0 or off",
                        c.item
                    )))
                }
            },
            Some("colour") => color::hex(color::parse(v)?).to_ascii_lowercase(),
            Some("picture") | Some("animation") => {
                if v.is_empty() || v.chars().any(char::is_whitespace) {
                    return Err(CliError::Usage(format!(
                        "{} takes a FileId, such as the `file_id` `pixoo --profile <NAME> publish` reports",
                        c.item
                    )));
                }
                v.to_string()
            }
            _ => {
                return Err(CliError::Usage(format!(
                    "{} is an item of type {item_type}, which this command cannot set",
                    c.item
                )))
            }
        };
        let before = item["ItemValue"].as_str().unwrap_or("").to_string();
        item["ItemValue"] = json!(value);
        if matches!(kind(item_type), Some("picture") | Some("animation")) {
            item["ItemValueName"] = json!(value);
        }
        out.push(Changed {
            item: c.item.clone(),
            item_type,
            before,
            after: value,
        });
    }
    Ok(out)
}

/// A font's name from `Channel/ItemSearch`'s answer, for a font item's
/// `ItemValueName`.
pub fn font_name(search: &Value, font: &str) -> Option<String> {
    search["SearchList"]
        .as_array()?
        .iter()
        .find(|f| {
            f["ItemValue"].as_str() == Some(font)
                || f["ItemValue"].as_i64().map(|n| n.to_string()).as_deref() == Some(font)
        })
        .and_then(|f| f["ItemValueName"].as_str())
        .map(str::to_string)
}

/// The `Channel/ItemSearch` request listing a font item's choices.
pub fn font_search(clock_id: u32, item: &str) -> Value {
    json!({"ClockId": clock_id, "ItemId": item, "Key": "", "StartNum": 1, "EndNum": 500, "Language": "en"})
}

/// The `Channel/SetClockConfig` body: both parts, split where
/// `GetClockConfig` split them.
pub fn set_body(device_id: i64, clock_id: u32, form: &Value) -> Value {
    json!({
        "DeviceId": device_id,
        "ClockId": clock_id,
        "Language": "en",
        "ItemList": form["ItemList"].as_array().cloned().unwrap_or_default(),
        "ItemList2": form["ItemList2"].as_array().cloned().unwrap_or_default(),
    })
}

/// The `Channel/UploadClockConfig` body, as the app builds it
/// (`WifiChannelModel.G0`): the first part of the form only, each missing
/// `ControlOtherItemShow` an empty list, and a weekday item's first value
/// moved to the end.
pub fn share_body(
    device_id: i64,
    clock_id: u32,
    name: &str,
    description: &str,
    form: &Value,
) -> Result<Value, CliError> {
    let name = name.trim();
    let description = description.trim();
    if name.is_empty() || description.is_empty() {
        return Err(CliError::Usage(
            "a shared face needs a --name and a --description, as in the app".into(),
        ));
    }
    let mut list = form["ItemList"].as_array().cloned().unwrap_or_default();
    for item in &mut list {
        if item["ControlOtherItemShow"].is_null() {
            item["ControlOtherItemShow"] = json!([]);
        }
    }
    if let Some(week) = list.iter_mut().find(|i| i["ItemType"] == WEEKDAY) {
        if let Some(v) = week["ItemValueS"].as_array_mut().filter(|v| v.len() == 7) {
            let first = v.remove(0);
            v.push(first);
        }
    }
    Ok(json!({
        "DeviceId": device_id,
        "ClockId": clock_id,
        "Language": "en",
        "Name": name,
        "Explain": description,
        "ItemList": list,
    }))
}

/// A form as rows to print: item, kind (or the type number), value, and what
/// switch shows it.
pub fn rows(form: &Value) -> Vec<Value> {
    items(form)
        .map(|i| {
            let t = i["ItemType"].as_i64().unwrap_or(-1);
            let value = match i["ItemValueS"].as_array() {
                Some(v) if i["ItemValue"].as_str().unwrap_or("").is_empty() => json!(v),
                _ => i["ItemValue"].clone(),
            };
            json!({
                "item": i["ItemId"],
                "type": t,
                "kind": kind(t),
                "value": value,
                "name": i["ItemValueName"].as_str().filter(|s| !s.is_empty()),
                "shown_by": i["ShowByOtherItemId"].as_str().filter(|s| !s.is_empty()),
            })
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fixture(name: &str) -> Value {
        let p = format!("{}/tests/fixtures/{name}", env!("CARGO_MANIFEST_DIR"));
        serde_json::from_str(&std::fs::read_to_string(&p).unwrap()).unwrap()
    }

    fn change(s: &str) -> Change {
        parse_change(s).unwrap()
    }

    #[test]
    fn the_panel_is_picked_by_address_or_as_the_only_one() {
        let list = fixture("cloud-device-list.json");
        let at = pick_device(&list, Some("192.0.2.20")).unwrap();
        assert_eq!((at.id, at.how), (100000002, Pick::Address));
        let one = json!({"DeviceList": [list["DeviceList"][0].clone()]});
        let only = pick_device(&one, Some("192.0.2.99")).unwrap();
        assert_eq!((only.id, only.how), (100000001, Pick::Only));
        assert_eq!(pick_device(&one, None).unwrap().id, 100000001);
        let e = pick_device(&list, Some("192.0.2.99")).unwrap_err();
        assert_eq!(e.exit_code(), 2, "{}", e.message());
        assert!(
            e.message().contains("--device-id") && e.message().contains("100000002"),
            "{}",
            e.message()
        );
        assert_eq!(
            pick_device(&json!({"DeviceList": []}), None)
                .unwrap_err()
                .exit_code(),
            4
        );
    }

    #[test]
    fn a_face_is_shown_through_the_cloud_by_device_and_face() {
        assert_eq!(
            select_body(100000001, 61),
            fixture("cloud-select-face-request.json")
        );
    }

    #[test]
    fn changes_are_item_equals_value() {
        assert_eq!(
            change("TextColor=#fff"),
            Change {
                item: "TextColor".into(),
                value: "#fff".into()
            }
        );
        assert_eq!(change("UserMessage=a=b").value, "a=b");
        for bad in ["HourColor", "=1", " =1"] {
            assert_eq!(parse_change(bad).unwrap_err().exit_code(), 2, "{bad}");
        }
    }

    #[test]
    fn values_are_checked_against_the_item_type() {
        let mut form = fixture("face-config.json");
        let done = apply(
            &mut form,
            &[
                change("HourColor=#FFE9C4"),
                change("HourXpos=15"),
                change("HourSwitch=on"),
                change("ClockImg=group1/M00/00/00/dummy-file-id"),
                change("CustomDialFontList5=22"),
                change("UserMessage=:"),
                change("LeftPic=group1/M00/00/00/dummy-animation"),
            ],
        )
        .unwrap();
        assert_eq!(done.len(), 7);
        assert_eq!(done[0].before, "#ebe500");
        assert_eq!(done[0].after, "#ffe9c4");
        let get = |id: &str| items(&form).find(|i| i["ItemId"] == id).unwrap().clone();
        assert_eq!(get("HourSwitch")["ItemValue"], "1");
        assert_eq!(
            get("ClockImg")["ItemValueName"],
            "group1/M00/00/00/dummy-file-id"
        );
        assert_eq!(get("UserMessage")["ItemValue"], ":");
        // A font's id is set; its name is left for the caller to fill.
        assert_eq!(get("CustomDialFontList5")["ItemValue"], "22");
        assert_eq!(get("CustomDialFontList5")["ItemValueName"], "small font");
        assert_eq!(done[4].before, "34");
        assert_eq!(
            get("LeftPic")["ItemValue"],
            "group1/M00/00/00/dummy-animation"
        );
        assert_eq!(
            get("LeftPic")["ItemValueName"],
            "group1/M00/00/00/dummy-animation"
        );
        // An item in the second part is found and changed there.
        apply(&mut form, &[change("NoiseColor=#F00")]).unwrap();
        assert_eq!(form["ItemList2"][0]["ItemValue"], "#ff0000");

        for bad in [
            "HourXpos=left",
            "HourSwitch=maybe",
            "HourColor=nope",
            "CustomDialFontList5=big",
            "ClockImg= ",
            "LeftPic=two words",
            "RestoreId=1",
            "NoSuchItem=1",
        ] {
            let e = apply(&mut form.clone(), &[change(bad)]).unwrap_err();
            assert_eq!(e.exit_code(), 2, "{bad}: {}", e.message());
        }
    }

    #[test]
    fn a_font_name_comes_from_the_item_search() {
        let search = json!({"SearchList": [
            {"ItemValue": "2", "ItemValueName": "small font"},
            {"ItemValue": "22", "ItemValueName": "large clock numerals"}
        ]});
        assert_eq!(
            font_name(&search, "22").as_deref(),
            Some("large clock numerals")
        );
        assert_eq!(font_name(&search, "9"), None);
    }

    #[test]
    fn set_keeps_the_split_and_share_sends_the_first_part_as_the_app_does() {
        let form = fixture("face-config.json");
        let set = set_body(100000001, 284, &form);
        assert_eq!(
            set["ItemList"].as_array().unwrap().len(),
            form["ItemList"].as_array().unwrap().len()
        );
        assert_eq!(set["ItemList2"].as_array().unwrap().len(), 1);

        let share = share_body(100000001, 284, " Hearth ", "A fire", &form).unwrap();
        assert_eq!(share["Name"], "Hearth");
        let list = share["ItemList"].as_array().unwrap();
        assert_eq!(list.len(), form["ItemList"].as_array().unwrap().len());
        assert!(list.iter().all(|i| i["ControlOtherItemShow"].is_array()));
        let week = list.iter().find(|i| i["ItemType"] == WEEKDAY).unwrap();
        assert_eq!(week["ItemValueS"][0], "MON");
        assert_eq!(week["ItemValueS"][6], "SUN");
        assert!(share.get("ItemList2").is_none());

        for (n, d) in [("", "x"), ("x", "  ")] {
            assert_eq!(share_body(1, 284, n, d, &form).unwrap_err().exit_code(), 2);
        }
    }

    #[test]
    fn changes_reach_the_shared_copy_and_its_question() {
        let mut form = fixture("face-config.json");
        let changes = [
            change("ClockImg=group1/M00/00/00/dummy-new"),
            change("HourColor=#E8F2FF"),
        ];
        let done = apply(&mut form, &changes).unwrap();
        assert_eq!(done.len(), 2);
        let share = share_body(100000001, 284, "Lakeside Clock", "A lake", &form).unwrap();
        let item = |id: &str| {
            share["ItemList"]
                .as_array()
                .unwrap()
                .iter()
                .find(|i| i["ItemId"] == id)
                .cloned()
                .unwrap()
        };
        assert_eq!(item("ClockImg")["ItemValue"], "group1/M00/00/00/dummy-new");
        assert_eq!(
            item("ClockImg")["ItemValueName"],
            "group1/M00/00/00/dummy-new"
        );
        assert_eq!(item("HourColor")["ItemValue"], "#e8f2ff");

        let q = share_question(284, " Lakeside Clock ", &changes);
        assert!(
            q.contains("face 284, with ClockImg, HourColor changed, as \"Lakeside Clock\""),
            "{q}"
        );
        let plain = share_question(284, "Hearth", &[]);
        assert!(plain.contains("face 284 as \"Hearth\""), "{plain}");
    }

    #[test]
    fn rows_name_each_item_with_its_kind() {
        let r = rows(&fixture("face-config.json"));
        let img = r.iter().find(|r| r["item"] == "ClockImg").unwrap();
        assert_eq!(img["kind"], "picture");
        let hour = r.iter().find(|r| r["item"] == "HourColor").unwrap();
        assert_eq!(hour["shown_by"], "HourSwitch");
        let week = r.iter().find(|r| r["item"] == "WeekNames").unwrap();
        assert!(week["value"].is_array() && week["kind"].is_null());
    }
}
