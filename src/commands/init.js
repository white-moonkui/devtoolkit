'use strict';

const fs = require('fs').promises;
const path = require('path');
const chalk = require('chalk');
const { createSpinner, createLogger } = require('../utils/logger');
const { isGitRepo } = require('../utils/git');

const log = createLogger('init');

// Default configuration
const DEFAULT_CONFIG = {
    plugins: [],
    test: {
        framework: 'auto',
        coverage: { threshold: 80 },
    },
    lint: {
        extensions: ['.js', '.ts', '.jsx', '.tsx', '.py'],
    },
    security: {
        severity: 'high',
        scanners: ['semgrep', 'trufflehog'],
    },
    evolution: {
        review: { required: true },
        sync: { auto: true },
    },
};

// Git hooks
const PRE_COMMIT_HOOK = `#!/bin/sh
# DevToolkit pre-commit hook
devtoolkit lint --staged --fix
devtoolkit security secrets --staged
`;

const PRE_PUSH_HOOK = `#!/bin/sh
# DevToolkit pre-push hook
devtoolkit test --quick
devtoolkit evolution review --new
`;

/**
 * Initialize DevToolkit in current project
 */
async function initAction(options) {
    const spinner = createSpinner('Initializing DevToolkit...');
    spinner.start();

    try {
        const cwd = process.cwd();
        const configPath = path.join(cwd, '.devtoolkitrc.json');

        // Check if already initialized
        if (!options.force) {
            try {
                await fs.access(configPath);
                spinner.fail('DevToolkit already initialized. Use --force to overwrite.');
                return;
            } catch {
                // Not initialized, continue
            }
        }

        // Create config file
        await fs.writeFile(configPath, JSON.stringify(DEFAULT_CONFIG, null, 2));
        log.success('Created .devtoolkitrc.json');

        // Create .devtoolkit directory
        const devtoolkitDir = path.join(cwd, '.devtoolkit');
        await fs.mkdir(devtoolkitDir, { recursive: true });
        await fs.mkdir(path.join(devtoolkitDir, 'snapshots'), { recursive: true });

        // Create empty evolution file
        const evolutionPath = path.join(devtoolkitDir, 'evolution.json');
        try {
            await fs.access(evolutionPath);
        } catch {
            await fs.writeFile(evolutionPath, JSON.stringify([], null, 2));
            log.success('Created .devtoolkit/evolution.json');
        }

        // Install git hooks if in git repo
        if (await isGitRepo(cwd)) {
            const hooksDir = path.join(cwd, '.git', 'hooks');
            await fs.mkdir(hooksDir, { recursive: true });

            await fs.writeFile(path.join(hooksDir, 'pre-commit'), PRE_COMMIT_HOOK, {
                mode: 0o755,
            });
            await fs.writeFile(path.join(hooksDir, 'pre-push'), PRE_PUSH_HOOK, {
                mode: 0o755,
            });

            log.success('Installed git hooks');
        }

        spinner.succeed('DevToolkit initialized successfully!');

        console.log('\nNext steps:');
        console.log(chalk.cyan('  devtoolkit test') + '        - Run tests');
        console.log(chalk.cyan('  devtoolkit lint') + '        - Lint code');
        console.log(chalk.cyan('  devtoolkit evolution') + '   - Manage errors');
        console.log(chalk.cyan('  devtoolkit check') + '       - Run all checks');
    } catch (error) {
        spinner.fail('Initialization failed');
        log.error(error.message);
        process.exit(1);
    }
}

module.exports = function (program) {
    program
        .command('init')
        .description('Initialize DevToolkit in current project')
        .option('-f, --force', 'Overwrite existing config')
        .action(initAction);
};
