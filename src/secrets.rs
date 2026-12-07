//! The one optional credential: a GIPHY API key for music GIFs.
//! Read from `GIPHY_API_KEY`, then the keychain item `giphy-api-key` under
//! service `piekstra.pixoo`. Never written anywhere else.

use pk_cli_secrets::CredentialStore;

pub const GIPHY_ACCOUNT: &str = "giphy-api-key";
pub const GIPHY_ENV: &str = "GIPHY_API_KEY";
/// Test-only: point keychain reads at another service so tests never touch the real one.
pub const SERVICE_ENV: &str = "PIXOO_KEYCHAIN_SERVICE";

pub fn store() -> CredentialStore {
    match std::env::var(SERVICE_ENV).ok().filter(|s| !s.is_empty()) {
        Some(s) => CredentialStore::new(s),
        None => CredentialStore::for_binary(crate::config::BIN),
    }
}

pub fn giphy_key() -> Option<String> {
    if let Some(k) = std::env::var(GIPHY_ENV)
        .ok()
        .filter(|k| !k.trim().is_empty())
    {
        return Some(k.trim().to_string());
    }
    store()
        .get(GIPHY_ACCOUNT)
        .ok()
        .flatten()
        .map(|s| s.expose().to_string())
}
