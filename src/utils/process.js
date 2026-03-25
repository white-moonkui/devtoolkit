'use strict';

const { execa, ExecaError } = require('execa');
const { createSpinner } = require('./logger');

/**
 * Run a command with optional spinner
 */
async function runCommand(command, args = [], options = {}) {
    const {
        cwd = process.cwd(),
        spinner: showSpinner = false,
        spinnerText = `Running ${command}...`,
        timeout = 60000,
        env = {},
        stdio = showSpinner ? 'pipe' : 'inherit',
    } = options;

    const spinner = showSpinner ? createSpinner(spinnerText) : null;
    if (spinner) spinner.start();

    try {
        const result = await execa(command, args, {
            cwd,
            timeout,
            env: { ...process.env, ...env },
            stdio,
        });

        if (spinner) spinner.succeed(`${command} completed`);

        return {
            success: true,
            exitCode: result.exitCode,
            stdout: result.stdout,
            stderr: result.stderr,
        };
    } catch (error) {
        if (spinner) spinner.fail(`${command} failed`);

        if (error instanceof ExecaError) {
            return {
                success: false,
                exitCode: error.exitCode,
                stdout: error.stdout,
                stderr: error.stderr,
                timedOut: error.timedOut,
            };
        }

        throw error;
    }
}

/**
 * Run multiple commands in sequence
 */
async function runSequence(commands, options = {}) {
    const results = [];

    for (const { cmd, args, opts } of commands) {
        const result = await runCommand(cmd, args, { ...options, ...opts });
        results.push(result);

        // Stop on failure unless continueOnError is set
        if (!result.success && !options.continueOnError) {
            break;
        }
    }

    return results;
}

/**
 * Run multiple commands in parallel
 */
async function runParallel(commands, options = {}) {
    const promises = commands.map(({ cmd, args, opts }) =>
        runCommand(cmd, args, { ...options, ...opts })
    );

    return Promise.all(promises);
}

/**
 * Check if a command is available
 */
async function commandExists(command) {
    try {
        await execa(command, ['--version'], { stdio: 'ignore' });
        return true;
    } catch {
        try {
            // Try without --version flag
            await execa(command, { stdio: 'ignore' });
            return true;
        } catch {
            return false;
        }
    }
}

class ProcessError extends Error {
    constructor({ command, exitCode, stderr, stdout, timedOut }) {
        super(`Command failed: ${command}\n${stderr || stdout || ''}`);
        this.name = 'ProcessError';
        this.command = command;
        this.exitCode = exitCode;
        this.stderr = stderr;
        this.stdout = stdout;
        this.timedOut = timedOut;
    }
}

module.exports = {
    runCommand,
    runSequence,
    runParallel,
    commandExists,
    ProcessError,
};
