'use strict';

const fs = require('fs');
const path = require('path');
const { runCommand } = require('../utils/process');
const { createSpinner, outputJson, formatSuccess, formatError } = require('../utils/logger');

/**
 * Detect linter
 */
function detectLinter() {
    // Check for Biome
    if (fs.existsSync('biome.json') || fs.existsSync('.biome.json')) {
        return 'biome';
    }

    // Check for ESLint
    if (
        fs.existsSync('.eslintrc.json') ||
        fs.existsSync('.eslintrc.js') ||
        fs.existsSync('eslint.config.js') ||
        fs.existsSync('eslint.config.mjs')
    ) {
        return 'eslint';
    }

    // Check for Python
    if (fs.existsSync('pyproject.toml')) {
        return 'ruff';
    }

    return 'eslint'; // Default
}

/**
 * Run lint
 */
async function lintAction(options) {
    const spinner = createSpinner('Linting code...');
    spinner.start();

    try {
        const linter = detectLinter();
        const args = [];

        switch (linter) {
            case 'biome':
                args.push(options.fix ? 'check' : 'ci');
                args.push('.');
                if (options.fix) args.push('--write');
                break;

            case 'eslint':
                args.push('.');
                if (options.fix) args.push('--fix');
                if (options.staged) {
                    // Get staged files
                    const { execSync } = require('child_process');
                    const staged = execSync('git diff --cached --name-only --diff-filter=ACM')
                        .toString()
                        .split('\n')
                        .filter(f => /\.(js|ts|jsx|tsx)$/.test(f));
                    args.length = 0;
                    args.push(...staged);
                    if (options.fix) args.push('--fix');
                }
                break;

            case 'ruff':
                args.push('check', '.');
                if (options.fix) args.push('--fix');
                break;
        }

        spinner.text = `Running ${linter}...`;

        const result = await runCommand(linter, args, { stdio: 'inherit' });

        if (result.success) {
            spinner.succeed('Linting passed!');
        } else {
            spinner.fail('Linting failed');
            if (options.json) {
                outputJson(formatError('Linting failed'));
            }
            process.exit(1);
        }

        // Format check
        if (!options.fix) {
            const formatter =
                linter === 'biome' ? 'biome' : linter === 'ruff' ? 'ruff' : 'prettier';
            const formatArgs =
                formatter === 'biome'
                    ? ['format', '.']
                    : formatter === 'ruff'
                      ? ['format', '--check', '.']
                      : ['--check', '.'];

            try {
                await runCommand(formatter, formatArgs, { stdio: 'inherit' });
                console.log('Format check passed!');
            } catch {
                console.warn('Format check failed. Run with --fix to auto-fix.');
            }
        }
    } catch (error) {
        spinner.fail('Lint execution failed');
        console.error(error.message);
        process.exit(1);
    }
}

module.exports = function (program) {
    program
        .command('lint')
        .description('Lint and format code')
        .option('--fix', 'Auto-fix issues')
        .option('--staged', 'Only check staged files')
        .option('--json', 'JSON output')
        .action(lintAction);
};
