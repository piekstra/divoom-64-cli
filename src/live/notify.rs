//! Notifications: a card shown for a while, then the previous picture back.

use std::collections::HashMap;

use pk_cli_core::CliError;
use serde::{Deserialize, Serialize};

use crate::app::What;
use crate::render::color;
use crate::render::scene::Scene;
use crate::render::templates;

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct Notification {
    /// The message.
    pub text: String,
    /// A short heading (default "NOTICE").
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub title: Option<String>,
    /// Accent colour.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub color: Option<String>,
    /// Seconds on screen (default 8, at most 300).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub duration: Option<u64>,
    /// Beep the panel's buzzer.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub sound: Option<bool>,
}

pub const DEFAULT_SECS: u64 = 8;
pub const MAX_SECS: u64 = 300;

impl Notification {
    pub fn validate(&self) -> Result<(), CliError> {
        if self.text.trim().is_empty() {
            return Err(CliError::Usage("notification text is empty".into()));
        }
        if let Some(c) = &self.color {
            color::parse(c)?;
        }
        if self.duration.is_some_and(|d| d == 0 || d > MAX_SECS) {
            return Err(CliError::Usage(format!(
                "duration must be 1-{MAX_SECS} seconds"
            )));
        }
        Ok(())
    }

    pub fn secs(&self) -> u64 {
        self.duration.unwrap_or(DEFAULT_SECS)
    }

    pub fn what(&self) -> Result<What, CliError> {
        self.validate()?;
        let mut p = HashMap::new();
        p.insert("text".to_string(), self.text.clone());
        if let Some(t) = &self.title {
            p.insert("title".to_string(), t.to_uppercase());
        }
        if let Some(c) = &self.color {
            p.insert("color".to_string(), c.clone());
        }
        let scene = Scene::parse(templates::build("notification", &p)?)?;
        Ok(What::Scene {
            scene,
            base_dir: String::new(),
            vars: HashMap::new(),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn builds_a_card_and_validates() {
        let n = Notification {
            text: "Build passed".into(),
            title: Some("ci".into()),
            color: Some("green".into()),
            duration: Some(5),
            sound: None,
        };
        assert!(matches!(n.what().unwrap(), What::Scene { .. }));
        let bad = Notification {
            duration: Some(0),
            ..n.clone()
        };
        assert!(bad.validate().is_err());
        let empty = Notification {
            text: " ".into(),
            ..n
        };
        assert!(empty.validate().is_err());
    }
}
