//! Labkit launcher.
//!
//! This binary is packaged as the `AppRun` entry point of the Labkit AppImage.
//! It either dispatches to one of the four bundled tools or handles the
//! launcher's own options. Dispatch never consults `PATH`.

use std::env;
use std::ffi::OsString;
use std::os::unix::process::CommandExt;
use std::path::{Path, PathBuf};
use std::process::{self, Command};

pub const TOOLS: [&str; 4] = ["sops", "age", "age-keygen", "uv"];

const USAGE: &str = "\
labkit - portable workstation toolkit

Usage:
  labkit <tool> [args...]   run a bundled tool
  labkit --list             list bundled tools
  labkit --help             show this help
  labkit --version          show launcher version

Bundled tools: sops, age, age-keygen, uv

The AppImage runtime handles its own --appimage-* options before labkit runs.";

fn main() {
    let mut args = env::args_os().skip(1);
    let first = match args.next() {
        Some(arg) => arg,
        None => fail("missing selector"),
    };

    match first.to_str() {
        Some("--help" | "-h") => println!("{USAGE}"),
        Some("--version" | "-V") => println!("labkit {}", env!("CARGO_PKG_VERSION")),
        Some("--list") => {
            for tool in TOOLS {
                println!("{tool}");
            }
        }
        Some(name) if TOOLS.contains(&name) => exec_tool(name, args),
        _ => fail(&format!("unknown selector '{}'", first.to_string_lossy())),
    }
}

fn exec_tool(tool: &str, args: impl Iterator<Item = OsString>) -> ! {
    let path = tool_path(tool);
    let error = Command::new(&path).args(args).exec();

    eprintln!("labkit: cannot execute {}: {error}", path.display());
    process::exit(127);
}

fn tool_path(tool: &str) -> PathBuf {
    let appdir = env::var_os("APPDIR").unwrap_or_default();
    Path::new(&appdir).join("usr").join("bin").join(tool)
}

fn fail(message: &str) -> ! {
    eprintln!("labkit: {message}\n\n{USAGE}");
    process::exit(2);
}
