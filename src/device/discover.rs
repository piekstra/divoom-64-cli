//! Finding the panel. Divoom's service lists the devices that reported in
//! from the same public IP address; this is the lookup the Divoom app makes.
//! It sends no data beyond the request itself.

use pk_cli_core::CliError;
use serde::Serialize;
use serde_json::Value;

const URL: &str = "https://app.divoom-gz.com/Device/ReturnSameLANDevice";

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Found {
    pub name: String,
    pub ip: String,
    pub device_id: u64,
    pub mac: String,
    pub hardware: u64,
}

pub fn lookup() -> Result<Vec<Found>, CliError> {
    let client = pk_cli_http::client("pixoo", env!("CARGO_PKG_VERSION"))?;
    let resp = client
        .post(URL)
        .json(&serde_json::json!({}))
        .send()
        .map_err(|e| CliError::Upstream(format!("Divoom's device lookup failed: {e}")))?;
    let v = pk_cli_http::json_response(resp)?;
    parse(&v)
}

pub fn parse(v: &Value) -> Result<Vec<Found>, CliError> {
    if v["ReturnCode"].as_i64() != Some(0) {
        return Err(CliError::Upstream(format!(
            "Divoom's device lookup answered code {}",
            v["ReturnCode"]
        )));
    }
    Ok(v["DeviceList"]
        .as_array()
        .map(|a| a.as_slice())
        .unwrap_or_default()
        .iter()
        .filter_map(|d| {
            Some(Found {
                name: d["DeviceName"].as_str()?.to_string(),
                ip: d["DevicePrivateIP"].as_str()?.to_string(),
                device_id: d["DeviceId"].as_u64().unwrap_or(0),
                mac: d["DeviceMac"].as_str().unwrap_or("").to_string(),
                hardware: d["Hardware"].as_u64().unwrap_or(0),
            })
        })
        .collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    const LAN: &str = include_str!("../../tests/fixtures/same-lan-devices.json");

    #[test]
    fn parses_the_lan_lookup() {
        let found = parse(&serde_json::from_str(LAN).unwrap()).unwrap();
        assert_eq!(found.len(), 2);
        assert_eq!(found[0].name, "Pixoo64");
        assert_eq!(found[0].ip, "192.0.2.10");
        assert_eq!(found[0].device_id, 100000001);
        assert_eq!(found[0].mac, "000000000001");
        assert_eq!(found[0].hardware, 400);
    }

    #[test]
    fn a_failed_lookup_is_an_upstream_error() {
        let e = parse(&serde_json::json!({"ReturnCode": 1, "ReturnMessage": "no"})).unwrap_err();
        assert!(matches!(e, CliError::Upstream(_)));
        assert!(parse(&serde_json::json!({"ReturnCode": 0}))
            .unwrap()
            .is_empty());
    }

    #[test]
    fn fixtures_carry_only_dummy_identities() {
        // Every object, however deep: a comment's replies and an inbox's
        // entries carry people too.
        fn objects<'a>(v: &'a Value, out: &mut Vec<&'a Value>) {
            match v {
                Value::Object(m) => {
                    out.push(v);
                    m.values().for_each(|x| objects(x, out));
                }
                Value::Array(a) => a.iter().for_each(|x| objects(x, out)),
                _ => {}
            }
        }
        let mut paths =
            vec![std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures")];
        let mut upgrade_ids = 0;
        while let Some(path) = paths.pop() {
            if path.is_dir() {
                let inside = std::fs::read_dir(&path).unwrap();
                paths.extend(inside.map(|e| e.unwrap().path()));
                continue;
            }
            if path.extension().and_then(|e| e.to_str()) != Some("json") {
                continue;
            }
            let v: Value = serde_json::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
            let mut all = Vec::new();
            objects(&v, &mut all);
            for d in all {
                if let Some(ip) = d["DevicePrivateIP"].as_str() {
                    assert!(ip.starts_with("192.0.2."), "{}: {ip}", path.display());
                }
                // An id of 0 is "none"; ids come as numbers or strings.
                for key in [
                    "DeviceId",
                    "UserId",
                    "user_id",
                    "Token",
                    "AckUserId",
                    "SomeOneUserId",
                    "AuthorUserId",
                    "TargetUserId",
                ] {
                    let id = d[key]
                        .as_u64()
                        .or_else(|| d[key].as_str().and_then(|s| s.parse().ok()));
                    if let Some(id) = id.filter(|id| *id != 0) {
                        upgrade_ids += usize::from(key == "user_id");
                        assert!(
                            (100000001..=100000099).contains(&id),
                            "{}: {key} {id}",
                            path.display()
                        );
                    }
                }
                if let Some(mac) = d["DeviceMac"].as_str() {
                    assert!(mac.starts_with("0000000000"), "{}: {mac}", path.display());
                }
                if let Some(name) = d["DeviceName"].as_str() {
                    assert!(name.starts_with("Pixoo"), "{}: {name}", path.display());
                }
                // People are `owner` or `viewer-NN`.
                for key in ["NickName", "UserName", "AckUserNickName"] {
                    if let Some(name) = d[key].as_str().filter(|n| !n.is_empty()) {
                        let viewer = name
                            .strip_prefix("viewer-")
                            .is_some_and(|n| n.len() == 2 && n.chars().all(|c| c.is_ascii_digit()));
                        assert!(
                            name == "owner" || viewer,
                            "{}: {key} {name}",
                            path.display()
                        );
                    }
                }
            }
        }
        assert!(upgrade_ids > 0, "the fixtures in subfolders were not read");
    }
}
