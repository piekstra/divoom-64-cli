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
        let dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures");
        for entry in std::fs::read_dir(dir).unwrap() {
            let path = entry.unwrap().path();
            if path.extension().and_then(|e| e.to_str()) != Some("json") {
                continue;
            }
            let v: Value = serde_json::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
            let mut devices = vec![v.clone()];
            devices.extend(v["DeviceList"].as_array().cloned().unwrap_or_default());
            for d in devices {
                if let Some(ip) = d["DevicePrivateIP"].as_str() {
                    assert!(ip.starts_with("192.0.2."), "{}: {ip}", path.display());
                }
                // DeviceId 0 is "no panel"; account ids are dummies too.
                for key in ["DeviceId", "UserId", "Token"] {
                    if let Some(id) = d[key].as_u64().filter(|id| *id != 0 || key != "DeviceId") {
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
            }
        }
    }
}
