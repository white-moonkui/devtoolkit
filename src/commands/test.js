'use strict';

const { runCommand } = require('../utils/process');
const { createSpinner, outputJson, formatSuccess, formatError } = require('../utils/logger');
const { getModuleConfig } = require('../config');
const { getChangedFiles } = require('../utils/git');

/**
 * Detect test framework
 */
async function detectFramework() {
    const fs = require('fs');
    const path = require('path');

    // Check package.json
    const pkgPath = path.join(process.cwd(), 'package.json');
    if (fs.existsSync(pkgPath)) {
        const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
        const deps = { ...pkg.dependencies, ...pkg.devDependencies };

        if (deps.vitest) return 'vitest';
        if (deps.jest) return 'jest';
        if (deps['@playwright/test']) return 'playwright';
        if (deps.cypress) return 'cypress';
    }

    // Check for Python
    if (
        fs.existsSync('pytest.ini') ||
        fs.existsSync('setup.cfg') ||
        fs.existsSync('pyproject.toml')
    ) {
        return 'pytest';
    }

    return 'jest'; // Default
}

/**
 * Run tests
 */
async function testAction(options) {
    const spinner = createSpinner('Running tests...');
    spinner.start();

    try {
        const framework =
            options.framework === 'auto' ? await detectFramework() : options.framework;

        const args = [];

        // Framework-specific arguments
        switch (framework) {
            case 'vitest':
                if (!options.watch) args.push('run');
                if (options.coverage) args.push('--coverage');
                if (options.json) args.push('--reporter=json');
                if (options.changed) {
                    const changed = await getChangedFiles();
                    args.push('--changed', ...changed.all);
                }
                break;

            case 'jest':
                if (options.coverage) args.push('--coverage');
                if (options.json) args.push('--json');
                if (options.watch) args.push('--watch');
                if (options.changed) args.push('--changedSince=main');
                break;

            case 'playwright':
                if (options.json) args.push('--reporter=json');
                break;

            case 'pytest':
                if (options.coverage) args.push('--cov');
                if (options.json) args.push('--json-report');
                break;
        }

        spinner.text = `Running ${framework} tests...`;

        const cmd = framework === 'vitest' ? 'npx' : framework;
        const cmdArgs = framework === 'vitest' ? ['vitest', ...args] : args;

        const result = await runCommand(cmd, cmdArgs, { stdio: 'inherit' });

        if (result.success) {
            spinner.succeed('Tests passed!');
        } else {
            spinner.fail('Tests failed');
            if (options.json) {
                outputJson(formatError('Tests failed', { exitCode: result.exitCode }));
            }
            process.exit(1);
        }
    } catch (error) {
        spinner.fail('Test execution failed');
        console.error(error.message);
        process.exit(1);
    }
}

module.exports = function (program) {
    program
        .command('test')
        .description('Run tests')
        .option(
            '-f, --framework <name>',
            'Test framework (auto/vitest/jest/playwright/pytest)',
            'auto'
        )
        .option('-c, --coverage', 'Generate coverage report')
        .option('-w, --watch', 'Watch mode')
        .option('--changed', 'Run only tests related to changed files')
        .option('--json', 'JSON output')
        .option('--quick', 'Quick mode (skip slow tests)')
        .action(testAction);
};
