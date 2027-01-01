//! Integration tests for the Labkit launcher.
//!
//! These tests run the compiled `labkit` binary directly (no AppImage) and
//! drive it through `APPDIR` with disposable fixture executables.

use std::env;
use std::fs;
use std::io::Write;
use std::os::unix::fs::PermissionsExt;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};

const TOOLS: [&str; 4] = ["sops", "age", "age-keygen", "uv"];

/// Fixture tool that reports its arguments, directory, environment and stdin,
/// then exits with a caller-controlled status.
const FIXTURE: &str = r#"#!/bin/sh
printf 'argv0=%s\n' "$0"
n=0
for a in "$@"; do
    n=$((n + 1))
    printf 'arg%d=<%s>\n' "$n" "$a"
done
printf 'argc=%s\n' "$n"
printf 'cwd=%s\n' "$(pwd)"
printf 'marker=%s\n' "${LABKIT_TEST_MARKER-}"
cat
exit "${LABKIT_TEST_EXIT:-0}"
"#;

static SEQUENCE: AtomicUsize = AtomicUsize::new(0);

/// Self-cleaning temporary directory.
struct TempDir(PathBuf);

impl TempDir {
    fn new(tag: &str) -> Self {
        let seq = SEQUENCE.fetch_add(1, Ordering::SeqCst);
        let path = env::temp_dir().join(format!("labkit-{}-{tag}-{seq}", std::process::id()));
        let _ = fs::remove_dir_all(&path);
        fs::create_dir_all(&path).unwrap();
        TempDir(path)
    }

    fn path(&self) -> &Path {
        &self.0
    }
}

impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn launcher() -> PathBuf {
    PathBuf::from(env!("CARGO_BIN_EXE_labkit"))
}

fn write_executable(dir: &Path, name: &str, body: &str) -> PathBuf {
    let path = dir.join(name);
    fs::write(&path, body).unwrap();
    fs::set_permissions(&path, fs::Permissions::from_mode(0o755)).unwrap();
    path
}

/// Create an AppDir with the four fixture tools installed under `usr/bin`.
fn appdir(tag: &str) -> TempDir {
    let base = TempDir::new(tag);
    let bin = base.path().join("AppDir/usr/bin");
    fs::create_dir_all(&bin).unwrap();
    for tool in TOOLS {
        write_executable(&bin, tool, FIXTURE);
    }
    base
}

fn launcher_command(app: &Path) -> Command {
    let mut command = Command::new(launcher());
    command.env("APPDIR", app);
    command
}

#[test]
fn help_exits_successfully_with_usage() {
    let out = Command::new(launcher()).arg("--help").output().unwrap();
    assert!(out.status.success());
    let stdout = String::from_utf8(out.stdout).unwrap();
    assert!(stdout.contains("Usage:"), "stdout: {stdout}");
    assert!(stdout.contains("labkit"));
}

#[test]
fn version_exits_successfully_and_names_launcher() {
    let out = Command::new(launcher()).arg("--version").output().unwrap();
    assert!(out.status.success());
    let stdout = String::from_utf8(out.stdout).unwrap();
    assert_eq!(
        stdout.trim(),
        format!("labkit {}", env!("CARGO_PKG_VERSION"))
    );
}

#[test]
fn list_prints_exactly_the_four_tools_one_per_line() {
    let out = Command::new(launcher()).arg("--list").output().unwrap();
    assert!(out.status.success());
    let stdout = String::from_utf8(out.stdout).unwrap();
    let lines: Vec<&str> = stdout.lines().collect();
    assert_eq!(lines, TOOLS);
}

#[test]
fn missing_selector_is_rejected_without_running_a_tool() {
    let out = Command::new(launcher()).output().unwrap();
    assert!(!out.status.success());
    assert!(out.stdout.is_empty());
    let stderr = String::from_utf8(out.stderr).unwrap();
    assert!(stderr.contains("missing selector"), "stderr: {stderr}");
}

#[test]
fn unknown_selector_is_rejected() {
    let out = Command::new(launcher()).arg("frobnicate").output().unwrap();
    assert!(!out.status.success());
    assert!(out.stdout.is_empty());
    let stderr = String::from_utf8(out.stderr).unwrap();
    assert!(stderr.contains("unknown selector"), "stderr: {stderr}");
    assert!(stderr.contains("frobnicate"), "stderr: {stderr}");
}

#[test]
fn path_selector_is_rejected_without_executing_it() {
    // A path such as /bin/sh must never be treated as a bundled tool even
    // though the file exists and is executable.
    let out = Command::new(launcher()).arg("/bin/sh").output().unwrap();
    assert!(!out.status.success());
    assert!(out.stdout.is_empty());
    let stderr = String::from_utf8(out.stderr).unwrap();
    assert!(stderr.contains("unknown selector"), "stderr: {stderr}");
}

#[test]
fn direct_execution_preserves_arguments_directory_environment_and_streams() {
    let base = appdir("direct");
    let bin = base.path().join("AppDir/usr/bin");

    let mut child = launcher_command(&base.path().join("AppDir"))
        .args(["sops", "a b", "", "--", "c"])
        .env("LABKIT_TEST_MARKER", "hello")
        .current_dir(base.path())
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    child
        .stdin
        .take()
        .unwrap()
        .write_all(b"piped-payload")
        .unwrap();

    let out = child.wait_with_output().unwrap();
    assert!(out.status.success());
    let stdout = String::from_utf8(out.stdout).unwrap();

    assert!(
        stdout.contains(&format!("argv0={}", bin.join("sops").display())),
        "stdout: {stdout}"
    );
    assert!(stdout.contains("arg1=<a b>"), "stdout: {stdout}");
    assert!(stdout.contains("arg2=<>"), "stdout: {stdout}");
    assert!(stdout.contains("arg3=<-->"), "stdout: {stdout}");
    assert!(stdout.contains("arg4=<c>"), "stdout: {stdout}");
    assert!(stdout.contains("argc=4"), "stdout: {stdout}");
    assert!(
        stdout.contains(&format!("cwd={}", base.path().display())),
        "stdout: {stdout}"
    );
    assert!(stdout.contains("marker=hello"), "stdout: {stdout}");
    assert!(stdout.contains("piped-payload"), "stdout: {stdout}");
}

#[test]
fn explicit_selector_wins_over_invocation_name() {
    let base = appdir("selector");
    let app = base.path().join("AppDir");
    let out = launcher_command(&app)
        .env("ARGV0", "/tmp/uv")
        .args(["age", "--version"])
        .output()
        .unwrap();
    assert!(out.status.success());
    let stdout = String::from_utf8(out.stdout).unwrap();
    assert!(stdout.contains(&format!("argv0={}", app.join("usr/bin/age").display())));
    assert!(stdout.contains("arg1=<--version>"));
}

#[test]
fn path_is_never_used_to_locate_bundled_tools() {
    let base = appdir("path-conflict");
    let conflict = base.path().join("pathdir");
    fs::create_dir_all(&conflict).unwrap();
    write_executable(
        &conflict,
        "sops",
        "#!/bin/sh\necho PATH-SOPS\nprintf 'argc=none\\n'\nexit 42\n",
    );

    let out = launcher_command(&base.path().join("AppDir"))
        .args(["sops", "x"])
        .env("PATH", &conflict)
        .env("LABKIT_TEST_MARKER", "appdir")
        .output()
        .unwrap();
    assert!(out.status.success());
    let stdout = String::from_utf8(out.stdout).unwrap();
    assert!(!stdout.contains("PATH-SOPS"), "stdout: {stdout}");
    assert!(stdout.contains("marker=appdir"), "stdout: {stdout}");
}

#[test]
fn tool_exit_status_is_preserved() {
    let base = appdir("exit-status");
    let out = launcher_command(&base.path().join("AppDir"))
        .args(["age", "--help"])
        .env("LABKIT_TEST_EXIT", "3")
        .output()
        .unwrap();
    assert_eq!(out.status.code(), Some(3));
}

#[test]
fn every_bundled_tool_is_dispatchable_directly() {
    let base = appdir("all-tools");
    for tool in TOOLS {
        let out = launcher_command(&base.path().join("AppDir"))
            .args([tool, "probe"])
            .output()
            .unwrap();
        assert!(out.status.success(), "{tool} failed to run");
        let stdout = String::from_utf8(out.stdout).unwrap();
        assert!(stdout.contains("arg1=<probe>"), "{tool}: {stdout}");
    }
}
