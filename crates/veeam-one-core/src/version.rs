use std::fmt;
use std::str::FromStr;

use crate::Error;

/// A Veeam ONE REST API version, `major.minor` (e.g. `2.4`). Request paths carry it as
/// `/api/v2.4/...`.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct ApiVersion {
    pub major: u16,
    pub minor: u16,
}

impl ApiVersion {
    pub const fn new(major: u16, minor: u16) -> Self {
        Self { major, minor }
    }

    /// The newest version this build knows.
    pub fn latest() -> Self {
        *crate::generated::KNOWN_VERSIONS
            .last()
            .expect("at least one spec")
    }

    /// The path prefix requests carry, e.g. `/api/v2.4`.
    pub fn prefix(self) -> String {
        format!("/api/v{self}")
    }
}

impl fmt::Display for ApiVersion {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}.{}", self.major, self.minor)
    }
}

impl FromStr for ApiVersion {
    type Err = Error;

    /// Accepts `2.4`, `v2.4` or `V2.4`.
    fn from_str(s: &str) -> Result<Self, Error> {
        let bad = || Error::Config(format!("not an API version: {s:?} (expected e.g. 2.4)"));
        let t = s.trim();
        let t = t.strip_prefix(['v', 'V']).unwrap_or(t);
        let (major, minor) = t.split_once('.').ok_or_else(bad)?;
        Ok(Self::new(
            major.parse().map_err(|_| bad())?,
            minor.parse().map_err(|_| bad())?,
        ))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_and_displays() {
        assert_eq!("2.4".parse::<ApiVersion>().unwrap(), ApiVersion::new(2, 4));
        assert_eq!(
            " v2.3 ".parse::<ApiVersion>().unwrap(),
            ApiVersion::new(2, 3)
        );
        assert_eq!(
            "V2.10".parse::<ApiVersion>().unwrap(),
            ApiVersion::new(2, 10)
        );
        assert_eq!(ApiVersion::new(2, 4).to_string(), "2.4");
        assert_eq!(ApiVersion::new(2, 4).prefix(), "/api/v2.4");
        assert!("2".parse::<ApiVersion>().is_err());
        assert!("2.4-rev1".parse::<ApiVersion>().is_err());
        assert!(ApiVersion::new(2, 3) < ApiVersion::new(2, 4));
        assert!(ApiVersion::new(2, 9) < ApiVersion::new(2, 10));
    }
}
