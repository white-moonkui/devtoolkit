'use strict';

const simpleGit = require('simple-git');

/**
 * Create a configured git instance
 */
function createGit(cwd = process.cwd()) {
    return simpleGit(cwd, {
        maxConcurrentProcesses: 3,
    });
}

/**
 * Check if directory is a git repo
 */
async function isGitRepo(cwd) {
    const git = createGit(cwd);
    try {
        await git.revparse(['--git-dir']);
        return true;
    } catch {
        return false;
    }
}

/**
 * Get comprehensive repo status
 */
async function getRepoStatus(cwd) {
    const git = createGit(cwd);

    const [status, branch, remotes] = await Promise.all([
        git.status(),
        git.branchLocal(),
        git.getRemotes(true),
    ]);

    return {
        branch: branch.current,
        tracking: branch.tracking,
        ahead: status.ahead,
        behind: status.behind,
        modified: status.modified,
        staged: status.staged,
        untracked: status.not_added,
        conflicted: status.conflicted,
        remotes: remotes.map(r => ({ name: r.name, url: r.refs.fetch })),
        isClean: status.files.length === 0,
    };
}

/**
 * Get changed files
 */
async function getChangedFiles(cwd) {
    const git = createGit(cwd);
    const status = await git.status();

    return {
        modified: status.modified,
        created: status.created,
        deleted: status.deleted,
        renamed: status.renamed.map(r => ({ from: r.from, to: r.to })),
        staged: status.staged,
        all: [
            ...status.modified,
            ...status.created,
            ...status.deleted,
            ...status.renamed.map(r => r.to),
        ],
    };
}

/**
 * Get current branch name
 */
async function getCurrentBranch(cwd) {
    const git = createGit(cwd);
    const branch = await git.branchLocal();
    return branch.current;
}

/**
 * Get commit history
 */
async function getCommitLog(count = 10, cwd) {
    const git = createGit(cwd);
    const log = await git.log({ maxCount: count });

    return log.all.map(commit => ({
        hash: commit.hash,
        date: commit.date,
        message: commit.message,
        author: commit.author_name,
    }));
}

module.exports = {
    createGit,
    isGitRepo,
    getRepoStatus,
    getChangedFiles,
    getCurrentBranch,
    getCommitLog,
};
