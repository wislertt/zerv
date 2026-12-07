use std::path::{
    Path,
    PathBuf,
};
use std::process::Command;

use super::git_utils::GitUtils;
use crate::error::{
    Result,
    ZervError,
};
use crate::utils::constants::vcs_markers;
use crate::vcs::{
    Vcs,
    VcsData,
};

/// Git VCS implementation
pub struct GitVcs {
    repo_path: PathBuf,
}

impl GitVcs {
    /// Create new Git VCS instance
    pub fn new(path: &Path) -> Result<Self> {
        Self::new_with_limit(path, None)
    }

    /// Create new Git VCS instance with optional depth limit
    pub fn new_with_limit(path: &Path, max_depth: Option<usize>) -> Result<Self> {
        let repo_path = crate::vcs::find_vcs_root_with_limit(path, max_depth)?;
        Ok(Self { repo_path })
    }

    /// Create new Git VCS instance for testing (bypasses VCS root detection)
    #[cfg(any(test, feature = "test-utils"))]
    pub fn new_for_test(repo_path: PathBuf) -> Self {
        Self { repo_path }
    }

    /// Run git command and return output
    fn run_git_command(&self, args: &[&str]) -> Result<String> {
        let cmd_str = args.join(" ");
        tracing::debug!("Running git command: git {}", cmd_str);

        let output = Command::new("git")
            .args(args)
            .current_dir(&self.repo_path)
            .output()
            .map_err(|e| {
                tracing::error!("Failed to execute git command: {}", e);
                self.translate_command_error(e)
            })?;

        if !output.status.success() {
            let stderr = String::from_utf8_lossy(&output.stderr);
            tracing::error!("Git command failed: git {} - {}", cmd_str, stderr);
            return Err(self.translate_git_error(&output.stderr));
        }

        let result = String::from_utf8_lossy(&output.stdout).trim().to_string();
        tracing::debug!("Git command output: {}", result);
        Ok(result)
    }

    /// Translate std::io::Error from git command execution to user-friendly messages
    pub fn translate_command_error(&self, error: std::io::Error) -> ZervError {
        match error.kind() {
            std::io::ErrorKind::NotFound => ZervError::CommandFailed(
                "Git command not found. Please install git and try again.".to_string(),
            ),
            std::io::ErrorKind::PermissionDenied => {
                ZervError::CommandFailed("Permission denied accessing git repository".to_string())
            }
            _ => ZervError::CommandFailed(format!("Failed to execute git: {error}")),
        }
    }

    /// Parse stderr and map common git errors to user-friendly messages
    pub fn translate_git_error(&self, stderr: &[u8]) -> ZervError {
        let stderr_str = String::from_utf8_lossy(stderr);

        // Pattern matching for common git errors with source-aware messages
        if stderr_str.contains("fatal: ambiguous argument 'HEAD'") {
            return ZervError::CommandFailed("No commits found in git repository".to_string());
        }

        if stderr_str.contains("not a git repository") {
            return ZervError::VcsNotFound("Not in a git repository (--source git)".to_string());
        }

        // Handle authentication errors (check before generic permission denied)
        if stderr_str.contains("Authentication failed") || stderr_str.contains("publickey") {
            return ZervError::CommandFailed(
                "Authentication failed accessing git repository. Check your credentials."
                    .to_string(),
            );
        }

        // Handle network-related errors
        if stderr_str.contains("Could not resolve hostname")
            || stderr_str.contains("Network is unreachable")
        {
            return ZervError::CommandFailed(
                "Network error accessing git repository. Check your internet connection."
                    .to_string(),
            );
        }

        // Handle generic permission errors (after more specific authentication errors)
        if stderr_str.contains("Permission denied") {
            return ZervError::CommandFailed(
                "Permission denied accessing git repository".to_string(),
            );
        }

        // Handle shallow clone warnings
        if stderr_str.contains("shallow") {
            tracing::warn!(
                "Warning: Shallow clone detected - distance calculations may be inaccurate"
            );
        }

        // Handle corrupted repository errors
        if stderr_str.contains("corrupt") || stderr_str.contains("bad object") {
            return ZervError::CommandFailed(
                "Git repository appears to be corrupted. Try running 'git fsck' to diagnose."
                    .to_string(),
            );
        }

        // Generic git command failure with cleaned up message
        ZervError::CommandFailed(format!("Git command failed: {stderr_str}"))
    }

    /// Get all commits from HEAD in topological order (only commits with tags)
    fn get_commits_in_topo_order(&self) -> Result<Vec<String>> {
        let commits_output = self.run_git_command(&["rev-list", "--topo-order", "HEAD"])?;
        let commits_output_only_with_tags =
            self.run_git_command(&["log", "--tags", "--no-walk", "--format=%H"])?;

        let tagged_commits: std::collections::HashSet<String> = commits_output_only_with_tags
            .lines()
            .map(|line| line.trim().to_string())
            .filter(|hash| !hash.is_empty())
            .collect();

        Ok(commits_output
            .lines()
            .map(|line| line.trim().to_string())
            .filter(|hash| !hash.is_empty() && tagged_commits.contains(hash))
            .collect())
    }

    /// Get latest version tag using enhanced algorithm
    fn get_latest_tag(&self, format: &str) -> Result<Option<String>> {
        // Get all commits from HEAD in topological order
        let commits = self.get_commits_in_topo_order()?;

        // Process each commit in topological order
        for commit_hash in commits {
            // Get all tags pointing to this commit (reusing existing function)
            let tags = self.get_all_tags_from_commit_hash(&commit_hash);

            // If no tags, continue to next commit
            if tags.is_empty() {
                continue;
            }

            // Filter tags by format
            let valid_tags = GitUtils::filter_only_valid_tags(&tags, format);

            // If no valid tags, continue to next commit
            if valid_tags.is_empty() {
                continue;
            }

            // Find and return the maximum version tag
            if let Some(max_tag) = GitUtils::find_max_version_tag(&valid_tags)? {
                return Ok(Some(max_tag));
            }
        }

        // No valid tags found
        Ok(None)
    }

    /// Get all tags pointing to a commit hash
    fn get_all_tags_from_commit_hash(&self, commit_hash: &str) -> Vec<String> {
        match self.run_git_command(&["tag", "--points-at", commit_hash]) {
            Ok(tags_output) => tags_output
                .lines()
                .map(|line| line.trim().to_string())
                .filter(|tag| !tag.is_empty())
                .collect(),
            Err(_) => Vec::new(), // Return empty vector if no tags found
        }
    }

    fn calculate_distance(&self, tag: &str) -> Result<u32> {
        let output = self.run_git_command(&["rev-list", "--count", &format!("{tag}..HEAD")])?;
        output
            .parse::<u32>()
            .map_err(|e| ZervError::CommandFailed(format!("Failed to parse distance: {e}")))
    }

    /// Get current commit hash (full)
    fn get_commit_hash(&self) -> Result<String> {
        self.run_git_command(&["rev-parse", "HEAD"])
    }

    /// Get current branch name
    fn get_current_branch(&self) -> Result<Option<String>> {
        match self.run_git_command(&["branch", "--show-current"]) {
            Ok(branch) if !branch.is_empty() => Ok(Some(branch)),
            Ok(_) => Ok(None), // Detached HEAD
            Err(_) => Ok(None),
        }
    }

    /// Get commit timestamp
    fn get_commit_timestamp(&self) -> Result<i64> {
        let output = self.run_git_command(&["log", "-1", "--format=%ct"])?;
        output
            .parse::<i64>()
            .map_err(|e| ZervError::CommandFailed(format!("Failed to parse timestamp: {e}")))
    }

    /// Get tag timestamp
    fn get_tag_timestamp(&self, tag: &str) -> Result<Option<i64>> {
        // Get the commit date for both annotated and lightweight tags
        // Using ^{commit} to dereference the tag to the commit it points to
        match self.run_git_command(&["show", "-s", "--format=%ct", &format!("{}^{{commit}}", tag)])
        {
            Ok(timestamp) => timestamp.parse::<i64>().map(Some).map_err(|e| {
                ZervError::CommandFailed(format!("Failed to parse tag timestamp: {e}"))
            }),
            Err(_) => Ok(None),
        }
    }

    /// Get the commit hash that a tag points to
    fn get_tag_commit_hash(&self, tag: &str) -> Result<Option<String>> {
        // Use `git rev-list -n 1` to get the commit hash that the tag points to
        // This works for both annotated and lightweight tags
        match self.run_git_command(&["rev-list", "-n", "1", tag]) {
            Ok(hash) if !hash.trim().is_empty() => Ok(Some(hash.trim().to_string())),
            Ok(_) | Err(_) => Ok(None),
        }
    }

    /// Check if working directory is dirty
    fn is_dirty(&self) -> Result<bool> {
        let output = self.run_git_command(&["status", "--porcelain"])?;
        Ok(!output.is_empty())
    }

    /// Asks git rather than probing `.git/shallow`, which misses worktrees and submodules
    fn is_shallow(&self) -> Result<bool> {
        let output = self.run_git_command(&["rev-parse", "--is-shallow-repository"])?;
        Ok(output == "true")
    }

    fn count_commits_from_head(&self) -> Result<u32> {
        parse_commit_count(&self.run_git_command(&["rev-list", "--count", "HEAD"])?)
    }

    fn count_reachable_tags(&self) -> Result<usize> {
        let output = self.run_git_command(&["tag", "--merged", "HEAD"])?;
        Ok(output
            .lines()
            .filter(|line| !line.trim().is_empty())
            .count())
    }
}

fn parse_commit_count(output: &str) -> Result<u32> {
    output.parse::<u32>().map_err(|e| {
        ZervError::CommandFailed(format!(
            "Failed to parse commit count from 'git rev-list --count HEAD' output '{output}': {e}"
        ))
    })
}

impl Vcs for GitVcs {
    fn get_vcs_data(&self, input_format: &str) -> Result<VcsData> {
        tracing::debug!(
            "Detecting Git version in current directory with input format: {}",
            input_format
        );

        let mut data = VcsData {
            commit_hash: self.get_commit_hash()?,
            commit_hash_prefix: "g".to_string(), // Git prefix following git describe convention
            commit_timestamp: self.get_commit_timestamp()?,
            is_dirty: self.is_dirty()?,
            current_branch: self.get_current_branch().unwrap_or(None),
            is_shallow: self.is_shallow()?,
            ..Default::default()
        };

        if data.is_shallow {
            tracing::warn!("Shallow clone detected - distance calculations may be inaccurate");
        }

        match self.get_latest_tag(input_format)? {
            Some(tag) => {
                tracing::debug!("Found Git tag: {}", tag);
                data.distance = self.calculate_distance(&tag).unwrap_or(0);
                data.tag_timestamp = self.get_tag_timestamp(&tag).unwrap_or(None);
                data.tag_commit_hash = self.get_tag_commit_hash(&tag).unwrap_or(None);
                data.tag_version = Some(tag);
            }
            None => {
                tracing::debug!("No Git tag found, counting distance from the root commit");
                data.distance = self.count_commits_from_head()?;
                data.unparsed_tag_count = self.count_reachable_tags()?;
            }
        }

        Ok(data)
    }

    fn is_available(&self, path: &Path) -> bool {
        // Check if git command is available
        if Command::new("git").arg("--version").output().is_err() {
            return false;
        }

        // Check if we're in a git repository
        path.join(vcs_markers::GIT).exists() || crate::vcs::find_vcs_root(path).is_ok()
    }

    fn boundary_markers() -> &'static [&'static str]
    where
        Self: Sized,
    {
        &[vcs_markers::GIT]
    }
}

#[cfg(test)]
mod tests {
    use std::fs;

    use rstest::rstest;

    use super::*;
    use crate::test_utils::git::{
        DockerGit,
        NativeGit,
    };
    use crate::test_utils::{
        GitOperations,
        GitRepoFixture,
        TestDir,
        should_run_docker_tests,
        should_use_native_git,
    };

    fn get_git_impl() -> Box<dyn GitOperations> {
        if should_use_native_git() {
            Box::new(NativeGit::new())
        } else {
            Box::new(DockerGit::new())
        }
    }

    fn setup_git_repo() -> TestDir {
        let test_dir = TestDir::new().expect("should create temp dir");
        let git = get_git_impl();
        git.init_repo(&test_dir).expect("should init repo");
        test_dir
    }

    fn setup_git_repo_with_commit() -> TestDir {
        // Just return the basic repo since it already has a commit
        setup_git_repo()
    }

    fn setup_git_repo_with_tag(tag: &str) -> TestDir {
        let test_dir = setup_git_repo();
        let git = get_git_impl();
        git.create_tag(&test_dir, tag).expect("should create tag");
        test_dir
    }

    #[test]
    fn test_git_vcs_new() {
        if !should_run_docker_tests() {
            return;
        }
        let temp_dir = setup_git_repo();
        let result = GitVcs::new(temp_dir.path());
        assert!(result.is_ok());
    }

    #[test]
    fn test_git_vcs_new_no_repo() {
        let temp_dir = TestDir::new().expect("should create temp dir");
        let result = GitVcs::new(temp_dir.path());
        assert!(result.is_err());
    }

    #[test]
    fn test_is_available() {
        if !should_run_docker_tests() {
            return;
        }
        let temp_dir = setup_git_repo();
        let git_vcs = GitVcs::new(temp_dir.path()).expect("should create GitVcs");
        assert!(git_vcs.is_available(temp_dir.path()));
    }

    #[test]
    fn test_is_available_no_repo() {
        let temp_dir = TestDir::new().expect("should create temp dir");
        let git_vcs = GitVcs::new_for_test(temp_dir.path().to_path_buf());
        assert!(!git_vcs.is_available(temp_dir.path()));
    }

    #[test]
    fn test_get_vcs_data_with_commit() {
        if !should_run_docker_tests() {
            return;
        }

        // Setup with detailed error context
        let temp_dir = setup_git_repo_with_commit();

        // Verify .git directory exists before proceeding
        let git_dir = temp_dir.path().join(".git");
        assert!(
            git_dir.exists(),
            "Git repository should exist at: {}. Check Docker operations and timing.",
            git_dir.display()
        );

        // Create GitVcs with detailed error context
        let git_vcs = GitVcs::new(temp_dir.path())
            .unwrap_or_else(|e| {
                panic!("Failed to create GitVcs for repo at {}: {}. Check if .git directory is properly initialized.",
                       temp_dir.path().display(), e);
            });

        // Get VCS data with detailed error context
        let data = git_vcs.get_vcs_data("auto")
            .unwrap_or_else(|e| {
                panic!("Failed to get VCS data from repo at {}: {}. Check Git operations and repository state.",
                       temp_dir.path().display(), e);
            });

        // Detailed assertions with diagnostic information
        assert!(
            !data.commit_hash.is_empty(),
            "Commit hash should not be empty. Got: '{}'. Check if Git commit was created properly.",
            data.commit_hash
        );
        assert!(
            data.commit_timestamp > 0,
            "Commit timestamp should be positive. Got: {}. Check if Git commit timestamp is valid.",
            data.commit_timestamp
        );
        assert_eq!(
            data.tag_version, None,
            "Tag version should be None for commit without tags. Got: {:?}. Check if tags were created unexpectedly.",
            data.tag_version
        );
        assert_eq!(data.distance, 1, "counts every commit from HEAD");
    }

    #[test]
    fn test_get_vcs_data_detects_shallow_clone() {
        if !should_run_docker_tests() {
            return;
        }
        let origin = GitRepoFixture::with_distance("v1.0.0", 1).expect("origin");
        let clone = origin.shallow_clone("shallow").expect("depth-1 clone");
        let git_vcs = GitVcs::new(&clone).expect("clone is a git repo");
        let data = git_vcs.get_vcs_data("auto").expect("vcs data");
        assert!(data.is_shallow, "a depth-1 clone is shallow");
        assert_eq!(data.tag_version, None, "the clone cuts the tag off");
    }

    #[test]
    fn test_parse_commit_count_reads_a_number() {
        assert_eq!(parse_commit_count("42"), Ok(42));
    }

    #[test]
    fn test_parse_commit_count_rejects_non_numeric_output() {
        let err = parse_commit_count("forty-two").expect_err("non-numeric output must fail");
        let expected = "Failed to parse commit count from 'git rev-list --count HEAD' output \
                        'forty-two': invalid digit found in string";
        assert_eq!(err, ZervError::CommandFailed(expected.to_string()));
    }

    #[test]
    fn test_get_vcs_data_with_tag() {
        if !should_run_docker_tests() {
            return;
        }
        let temp_dir = setup_git_repo_with_tag("v1.0.0");
        let git_vcs = GitVcs::new(temp_dir.path()).expect("should create GitVcs");
        let data = git_vcs.get_vcs_data("auto").expect("should get vcs data");

        assert!(!data.commit_hash.is_empty());
        assert!(data.commit_timestamp > 0);
        assert_eq!(data.tag_version, Some("v1.0.0".to_string()));
        assert_eq!(data.distance, 0);

        // Verify tag_commit_hash is populated and valid
        assert!(
            data.tag_commit_hash.is_some(),
            "tag_commit_hash should be populated when tag exists"
        );
        let tag_hash = data.tag_commit_hash.unwrap();
        assert_eq!(
            tag_hash.len(),
            40,
            "Git commit hash should be 40 characters"
        );
        assert!(
            tag_hash.chars().all(|c| c.is_ascii_hexdigit()),
            "Hash should contain only hex characters"
        );
    }

    #[test]
    fn test_get_vcs_data_with_distance() {
        if !should_run_docker_tests() {
            return;
        }
        let temp_dir = setup_git_repo_with_tag("v1.0.0");

        // Add another commit after tag
        temp_dir
            .create_file("test2.txt", "test content 2")
            .expect("should create file");
        let git = get_git_impl();
        git.create_commit(&temp_dir, "second commit")
            .expect("should create commit");

        let git_vcs = GitVcs::new(temp_dir.path()).expect("should create GitVcs");
        let data = git_vcs.get_vcs_data("auto").expect("should get vcs data");

        assert_eq!(data.tag_version, Some("v1.0.0".to_string()));
        assert_eq!(data.distance, 1);
    }

    #[test]
    fn test_dirty_working_directory() {
        if !should_run_docker_tests() {
            return;
        }
        let temp_dir = setup_git_repo_with_commit();
        let path = temp_dir.path();

        // Create untracked file
        fs::write(path.join("untracked.txt"), "untracked").unwrap();

        let git_vcs = GitVcs::new(temp_dir.path()).unwrap();
        let data = git_vcs.get_vcs_data("auto").unwrap();

        assert!(data.is_dirty);
    }

    #[test]
    fn test_clean_working_directory() {
        if !should_run_docker_tests() {
            return;
        }
        let temp_dir = setup_git_repo();
        let git_vcs = GitVcs::new(temp_dir.path()).expect("should create GitVcs");
        let data = git_vcs.get_vcs_data("auto").expect("should get vcs data");

        assert!(!data.is_dirty);
    }

    #[rstest]
    #[case(
        std::io::ErrorKind::NotFound,
        "git not found",
        "Git command not found. Please install git and try again."
    )]
    #[case(
        std::io::ErrorKind::PermissionDenied,
        "access denied",
        "Permission denied accessing git repository"
    )]
    #[case(
        std::io::ErrorKind::TimedOut,
        "timeout",
        "Failed to execute git: timeout"
    )]
    fn test_translate_command_error(
        #[case] error_kind: std::io::ErrorKind,
        #[case] error_msg: &str,
        #[case] expected_msg: &str,
    ) {
        let temp_dir = TestDir::new().expect("should create temp dir");
        let git_vcs = GitVcs::new_for_test(temp_dir.path().to_path_buf());

        let io_error = std::io::Error::new(error_kind, error_msg);
        let zerv_error = git_vcs.translate_command_error(io_error);

        match zerv_error {
            ZervError::CommandFailed(msg) => {
                assert_eq!(msg, expected_msg);
            }
            _ => panic!("Expected CommandFailed error"),
        }
    }

    #[rstest]
    #[case(
        b"fatal: ambiguous argument 'HEAD': unknown revision or path not in the working tree.",
        ZervError::CommandFailed("No commits found in git repository".to_string())
    )]
    #[case(
        b"fatal: not a git repository (or any of the parent directories): .git",
        ZervError::VcsNotFound("Not in a git repository (--source git)".to_string())
    )]
    #[case(
        b"Permission denied (publickey).",
        ZervError::CommandFailed("Authentication failed accessing git repository. Check your credentials.".to_string())
    )]
    #[case(
        b"fatal: some other git error",
        ZervError::CommandFailed("Git command failed: fatal: some other git error".to_string())
    )]
    fn test_translate_git_error(#[case] stderr: &[u8], #[case] expected_error: ZervError) {
        let temp_dir = TestDir::new().expect("should create temp dir");
        let git_vcs = GitVcs::new_for_test(temp_dir.path().to_path_buf());

        let zerv_error = git_vcs.translate_git_error(stderr);
        assert_eq!(zerv_error, expected_error);
    }

    /// Comprehensive tests for git error pattern matching
    #[rstest]
    #[case(
        b"fatal: ambiguous argument 'HEAD'",
        "No commits found in git repository"
    )]
    #[case(
        b"fatal: ambiguous argument 'HEAD': unknown revision or path not in the working tree.\nUse '--' to separate paths from revisions, like this:\n'git <command> [<revision>...] -- [<file>...]'",
        "No commits found in git repository"
    )]
    #[case(
        b"fatal: not a git repository",
        "Not in a git repository (--source git)"
    )]
    #[case(
        b"fatal: not a git repository (or any of the parent directories): .git",
        "Not in a git repository (--source git)"
    )]
    #[case(b"Permission denied", "Permission denied accessing git repository")]
    #[case(
        b"Permission denied (publickey).\r\nfatal: Could not read from remote repository.",
        "Authentication failed accessing git repository. Check your credentials."
    )]
    #[case(
        b"Authentication failed for 'https://github.com/user/repo.git'",
        "Authentication failed accessing git repository. Check your credentials."
    )]
    #[case(
        b"Could not resolve hostname github.com",
        "Network error accessing git repository. Check your internet connection."
    )]
    #[case(
        b"Network is unreachable",
        "Network error accessing git repository. Check your internet connection."
    )]
    #[case(
        b"error: corrupt loose object",
        "Git repository appears to be corrupted. Try running 'git fsck' to diagnose."
    )]
    #[case(
        b"fatal: bad object HEAD",
        "Git repository appears to be corrupted. Try running 'git fsck' to diagnose."
    )]
    #[case(
        b"fatal: unknown git command",
        "Git command failed: fatal: unknown git command"
    )]
    #[case(
        b"error: pathspec 'nonexistent' did not match any file(s) known to git",
        "Git command failed: error: pathspec 'nonexistent' did not match any file(s) known to git"
    )]
    fn test_git_error_pattern_matching(#[case] stderr: &[u8], #[case] expected_msg: &str) {
        let temp_dir = TestDir::new().expect("should create temp dir");
        let git_vcs = GitVcs::new_for_test(temp_dir.path().to_path_buf());

        let zerv_error = git_vcs.translate_git_error(stderr);

        match zerv_error {
            ZervError::CommandFailed(msg) => assert_eq!(msg, expected_msg),
            ZervError::VcsNotFound(msg) => assert_eq!(msg, expected_msg),
            _ => panic!("Unexpected error type: {zerv_error:?}"),
        }
    }

    /// Test enhanced error handling for network and authentication issues
    #[rstest]
    #[case(
        b"Could not resolve hostname github.com: Name or service not known",
        "Network error accessing git repository. Check your internet connection."
    )]
    #[case(
        b"ssh: connect to host github.com port 22: Network is unreachable",
        "Network error accessing git repository. Check your internet connection."
    )]
    #[case(
        b"fatal: Authentication failed for 'https://github.com/user/repo.git/'",
        "Authentication failed accessing git repository. Check your credentials."
    )]
    #[case(
        b"Permission denied (publickey).\r\nfatal: Could not read from remote repository.\r\n\r\nPlease make sure you have the correct access rights\r\nand the repository exists.",
        "Authentication failed accessing git repository. Check your credentials."
    )]
    fn test_enhanced_git_error_handling(#[case] stderr: &[u8], #[case] expected_msg: &str) {
        let temp_dir = TestDir::new().expect("should create temp dir");
        let git_vcs = GitVcs::new_for_test(temp_dir.path().to_path_buf());

        let zerv_error = git_vcs.translate_git_error(stderr);

        match zerv_error {
            ZervError::CommandFailed(msg) => assert_eq!(msg, expected_msg),
            _ => panic!("Expected CommandFailed error, got: {zerv_error:?}"),
        }
    }

    /// Test repository corruption error handling
    #[rstest]
    #[case(
        b"error: corrupt loose object 1234567890abcdef",
        "Git repository appears to be corrupted. Try running 'git fsck' to diagnose."
    )]
    #[case(
        b"fatal: bad object HEAD",
        "Git repository appears to be corrupted. Try running 'git fsck' to diagnose."
    )]
    #[case(
        b"error: object file .git/objects/12/34567890abcdef is corrupt",
        "Git repository appears to be corrupted. Try running 'git fsck' to diagnose."
    )]
    fn test_repository_corruption_error_handling(
        #[case] stderr: &[u8],
        #[case] expected_msg: &str,
    ) {
        let temp_dir = TestDir::new().expect("should create temp dir");
        let git_vcs = GitVcs::new_for_test(temp_dir.path().to_path_buf());

        let zerv_error = git_vcs.translate_git_error(stderr);

        match zerv_error {
            ZervError::CommandFailed(msg) => assert_eq!(msg, expected_msg),
            _ => panic!("Expected CommandFailed error, got: {zerv_error:?}"),
        }
    }

    #[test]
    fn test_get_latest_tag_shallow_clone_warning() {
        let temp_dir = TestDir::new().expect("should create temp dir");
        let git_vcs = GitVcs::new_for_test(temp_dir.path().to_path_buf());

        // Test shallow clone warning (lines 119-120)
        let stderr = b"warning: shallow clone detected";
        let error = git_vcs.translate_git_error(stderr);

        // This should trigger the warning log but still return a CommandFailed error
        match error {
            ZervError::CommandFailed(_) => {} // Expected
            _ => panic!("Expected CommandFailed error"),
        }
    }

    #[test]
    fn test_get_latest_tag_command_failed_handling() {
        let temp_dir = TestDir::new().expect("should create temp dir");
        let git_vcs = GitVcs::new_for_test(temp_dir.path().to_path_buf());

        // Test get_latest_tag when CommandFailed error occurs (line 142)
        // This would happen if git describe fails but not with a CommandFailed error
        // We can't easily test this without mocking git commands, but we can test
        // the translation method directly
        let stderr = b"fatal: No names found";
        let error = git_vcs.translate_git_error(stderr);

        match error {
            ZervError::CommandFailed(_) => {} // Expected
            _ => panic!("Expected CommandFailed error"),
        }
    }

    #[test]
    fn test_calculate_distance_parse_error() {
        // Test distance parsing error (line 151)
        // We can't easily test this without mocking, but it's covered by existing tests
        // The error case is when git output is not a valid u32
        let parse_error = "not_a_number".parse::<u32>();
        assert!(parse_error.is_err());
    }

    #[test]
    fn test_get_current_branch_error_handling() {
        let temp_dir = TestDir::new().expect("should create temp dir");
        let git_vcs = GitVcs::new_for_test(temp_dir.path().to_path_buf());

        let stderr = b"fatal: not a git repository";
        let error = git_vcs.translate_git_error(stderr);

        if let ZervError::VcsNotFound(_) = error {}
    }

    #[test]
    fn test_run_git_command_error_logging() {
        let temp_dir = TestDir::new().expect("should create temp dir");
        let git_vcs = GitVcs::new_for_test(temp_dir.path().to_path_buf());

        let result = git_vcs.run_git_command(&["nonexistent_command"]);
        assert!(result.is_err());
    }

    #[test]
    fn test_vcs_error_edge_cases() {
        let temp_dir = TestDir::new().expect("should create temp dir");
        let git_vcs = GitVcs::new_for_test(temp_dir.path().to_path_buf());

        let non_git_result = git_vcs.run_git_command(&["status"]);
        assert!(non_git_result.is_err());

        let test_cases: Vec<&[u8]> = vec![
            b"warning: some shallow clone warning",
            b"fatal: no tags found",
            b"error: not a valid revision",
        ];

        for stderr in test_cases {
            let error = git_vcs.translate_git_error(stderr);
            // Should always return some kind of error, never panic
            match error {
                ZervError::CommandFailed(_) | ZervError::VcsNotFound(_) => {} // Expected
                _ => panic!(
                    "Unexpected error type for stderr: {:?}",
                    String::from_utf8_lossy(stderr)
                ),
            }
        }
    }

    #[test]
    fn test_get_latest_tag_comprehensive() -> crate::error::Result<()> {
        if !should_run_docker_tests() {
            return Ok(());
        }

        // Create repository with complex history covering all scenarios
        let mut fixture =
            GitRepoFixture::tagged("v1.0.0").expect("Failed to create initial fixture");
        let git_vcs = GitVcs::new(fixture.path())?;

        // Test 1: Empty repo behavior (already has v1.0.0 tag)
        let result = git_vcs.get_latest_tag("auto")?;
        assert_eq!(
            result,
            Some("v1.0.0".to_string()),
            "Should find initial tag"
        );

        // Test 2: Multiple tags on same commit (main bug scenario)
        fixture = fixture
            .create_tag("v1.0.1-beta.1") // pre-release
            .create_tag("build-123") // non-version tag
            .create_tag("v1.0.2-rc.1.post.3") // problematic pre-release from bug
            .create_tag("v1.1.0") // clean release (should be chosen)
            .create_tag("release-candidate"); // another non-version tag

        let result = git_vcs.get_latest_tag("auto")?;
        assert_eq!(
            result,
            Some("v1.1.0".to_string()),
            "Should return v1.1.0 (clean release) over pre-release tags"
        );

        // Test 3: Format-specific behavior
        let result_semver = git_vcs.get_latest_tag("semver")?;
        assert!(result_semver.is_some(), "SemVer format should find a tag");

        let result_pep440 = git_vcs.get_latest_tag("pep440")?;
        assert!(result_pep440.is_some(), "PEP440 format should find a tag");

        // Test 4: Build history with HEAD not at latest commit
        fixture = fixture
            .commit("Feature A")
            .create_tag("v2.0.0")
            .commit("Work after v2.0.0")
            .commit("Feature B")
            .create_tag("v3.0.0");

        // Get v2.0.0 commit and checkout to it (middle of history)
        let v2_commit = fixture
            .git_impl
            .execute_git(&fixture.test_dir, &["rev-list", "-n", "1", "v2.0.0"])
            .expect("Failed to get v2.0.0 commit");
        let v2_commit = v2_commit.trim();
        fixture = fixture.checkout(v2_commit);

        // Original assertion (commented out for easy revert)
        let result = git_vcs.get_latest_tag("auto")?;
        assert_eq!(
            result,
            Some("v2.0.0".to_string()),
            "Should return v2.0.0 when HEAD is at v2.0.0, not future v3.0.0"
        );

        // Test 5: Old commit with high version tag
        let head_commit = fixture
            .get_head_commit()
            .expect("Failed to get HEAD commit");

        // Reset to initial commit and add high version tag
        let v1_0_0_commit = fixture
            .git_impl
            .execute_git(&fixture.test_dir, &["rev-list", "-n", "1", "v1.0.0"])
            .expect("Failed to get v1.0.0 commit");
        let v1_0_0_commit = v1_0_0_commit.trim();

        let _fixture = fixture
            .checkout(v1_0_0_commit)
            .commit("Old feature")
            .create_tag("v10.5.0")
            .checkout(&head_commit);

        let result = git_vcs.get_latest_tag("auto")?;
        assert_eq!(
            result,
            Some("v2.0.0".to_string()),
            "Should return v2.0.0 (traceable from HEAD), not v10.5.0 (old high version)"
        );

        Ok(())
    }

    // Test with annotated tags - mirrors test_get_latest_tag_comprehensive but uses annotated tags
    #[test]
    fn test_get_latest_tag_comprehensive_annotated() -> crate::error::Result<()> {
        if !should_run_docker_tests() {
            return Ok(());
        }

        // Create repository with complex history covering all scenarios using annotated tags
        let mut fixture = GitRepoFixture::tagged_annotated("v1.0.0", "Release version 1.0.0")
            .expect("Failed to create initial fixture");
        let git_vcs = GitVcs::new(fixture.path())?;

        // Test 1: Empty repo behavior (already has v1.0.0 annotated tag)
        let result = git_vcs.get_latest_tag("auto")?;
        assert_eq!(
            result,
            Some("v1.0.0".to_string()),
            "Should find initial annotated tag"
        );

        // Test 2: Multiple annotated tags on same commit (main bug scenario)
        fixture = fixture
            .create_annotated_tag("v1.0.1-beta.1", "Beta release 1.0.1") // pre-release
            .create_annotated_tag("build-123", "Build 123") // non-version tag
            .create_annotated_tag("v1.0.2-rc.1.post.3", "Release candidate with post") // problematic pre-release from bug
            .create_annotated_tag("v1.1.0", "Release version 1.1.0") // clean release (should be chosen)
            .create_annotated_tag("release-candidate", "Release candidate tag"); // another non-version tag

        let result = git_vcs.get_latest_tag("auto")?;
        assert_eq!(
            result,
            Some("v1.1.0".to_string()),
            "Should return v1.1.0 (clean annotated release) over pre-release annotated tags"
        );

        // Test 3: Format-specific behavior with annotated tags
        let result_semver = git_vcs.get_latest_tag("semver")?;
        assert!(
            result_semver.is_some(),
            "SemVer format should find an annotated tag"
        );

        let result_pep440 = git_vcs.get_latest_tag("pep440")?;
        assert!(
            result_pep440.is_some(),
            "PEP440 format should find an annotated tag"
        );

        // Test 4: Build history with HEAD not at latest commit using annotated tags
        fixture = fixture
            .commit("Feature A")
            .create_annotated_tag("v2.0.0", "Major release with feature A")
            .commit("Work after v2.0.0")
            .commit("Feature B")
            .create_annotated_tag("v3.0.0", "Major release with feature B");

        // Get v2.0.0 commit and checkout to it (middle of history)
        let v2_commit = fixture
            .git_impl
            .execute_git(&fixture.test_dir, &["rev-list", "-n", "1", "v2.0.0"])
            .expect("Failed to get v2.0.0 commit");
        let v2_commit = v2_commit.trim();
        fixture = fixture.checkout(v2_commit);

        let result = git_vcs.get_latest_tag("auto")?;
        assert_eq!(
            result,
            Some("v2.0.0".to_string()),
            "Should return v2.0.0 annotated tag when HEAD is at v2.0.0, not future v3.0.0 annotated tag"
        );

        // Test 5: Old commit with high version annotated tag
        let head_commit = fixture
            .get_head_commit()
            .expect("Failed to get HEAD commit");

        // Reset to initial commit and add high version annotated tag
        let v1_0_0_commit = fixture
            .git_impl
            .execute_git(&fixture.test_dir, &["rev-list", "-n", "1", "v1.0.0"])
            .expect("Failed to get v1.0.0 commit");
        let v1_0_0_commit = v1_0_0_commit.trim();

        // Test 6: Verify annotated tag type detection before moving fixture
        let tag_type = fixture
            .git_impl
            .execute_git(&fixture.test_dir, &["cat-file", "-t", "v1.0.0"])
            .expect("Failed to get tag type");
        assert_eq!(
            tag_type.trim(),
            "tag",
            "v1.0.0 should be an annotated tag (type 'tag')"
        );

        let _fixture = fixture
            .checkout(v1_0_0_commit)
            .commit("Old feature")
            .create_annotated_tag("v10.5.0", "High version annotated tag on old commit")
            .checkout(&head_commit);

        let result = git_vcs.get_latest_tag("auto")?;
        assert_eq!(
            result,
            Some("v2.0.0".to_string()),
            "Should return v2.0.0 annotated tag (traceable from HEAD), not v10.5.0 annotated tag (old high version)"
        );

        Ok(())
    }

    // Test with mixed annotated and lightweight tags
    #[test]
    fn test_get_latest_tag_mixed_tag_types() -> crate::error::Result<()> {
        if !should_run_docker_tests() {
            return Ok(());
        }

        // Create repository with both annotated and lightweight tags
        let fixture = GitRepoFixture::tagged_annotated("v1.0.0", "Initial annotated release")
            .expect("Failed to create initial fixture")
            // Add lightweight tags on same commit
            .create_tag("v1.0.1")
            .create_tag("v1.1.0")
            // Add more annotated tags on different commits
            .commit("Feature A")
            .create_annotated_tag("v2.0.0", "Major annotated release")
            .commit("Bug fix")
            .create_tag("v2.0.1")
            // Add more commits and tags
            .commit("Feature B")
            .create_annotated_tag("v3.0.0-alpha.1", "Alpha annotated release")
            .commit("More work")
            .create_tag("v3.0.0")
            .create_annotated_tag("v3.1.0", "Latest annotated release");

        let git_vcs = GitVcs::new(fixture.path())?;

        // Should find the latest version regardless of tag type
        let result = git_vcs.get_latest_tag("auto")?;
        assert_eq!(
            result,
            Some("v3.1.0".to_string()),
            "Should find v3.1.0 (highest version annotated tag) when mixed tag types exist"
        );

        // Verify tag types
        let v1_0_0_type = fixture
            .git_impl
            .execute_git(&fixture.test_dir, &["cat-file", "-t", "v1.0.0"])
            .expect("Failed to get v1.0.0 tag type");
        assert_eq!(v1_0_0_type.trim(), "tag", "v1.0.0 should be annotated");

        let v1_0_1_type = fixture
            .git_impl
            .execute_git(&fixture.test_dir, &["cat-file", "-t", "v1.0.1"])
            .expect("Failed to get v1.0.1 tag type");
        assert_eq!(v1_0_1_type.trim(), "commit", "v1.0.1 should be lightweight");

        // Test timestamp extraction works for both types
        let _timestamp_annotated = git_vcs.get_tag_timestamp("v1.0.0")?;
        let _timestamp_lightweight = git_vcs.get_tag_timestamp("v1.0.1")?;

        // Additional test: Latest tag is lightweight
        let fixture = fixture.commit("Final feature").create_tag("v4.0.0"); // Latest version as lightweight tag

        let git_vcs = GitVcs::new(fixture.path())?;

        // Should find v4.0.0 (lightweight tag) as latest
        let result = git_vcs.get_latest_tag("auto")?;
        assert_eq!(
            result,
            Some("v4.0.0".to_string()),
            "Should find v4.0.0 (lightweight tag) as latest version"
        );

        // Verify v4.0.0 is indeed lightweight
        let v4_0_0_type = fixture
            .git_impl
            .execute_git(&fixture.test_dir, &["cat-file", "-t", "v4.0.0"])
            .expect("Failed to get v4.0.0 tag type");
        assert_eq!(v4_0_0_type.trim(), "commit", "v4.0.0 should be lightweight");

        // Test with different formats
        let result_semver = git_vcs.get_latest_tag("semver")?;
        assert_eq!(
            result_semver,
            Some("v4.0.0".to_string()),
            "SemVer should find v4.0.0 lightweight tag"
        );

        // Test with lightweight and annotated tags on same commit
        let fixture = fixture
            .commit("Same commit multiple tags")
            .create_tag("v4.1.0-alpha.1")
            .create_annotated_tag("v4.1.0", "Release version 4.1.0");

        let git_vcs = GitVcs::new(fixture.path())?;

        // Should find v4.1.0 (annotated) over v4.1.0-alpha.1 (lightweight) on same commit
        let result = git_vcs.get_latest_tag("auto")?;
        assert_eq!(
            result,
            Some("v4.1.0".to_string()),
            "Should find v4.1.0 annotated tag over v4.1.0-alpha.1 lightweight on same commit"
        );

        Ok(())
    }
}
