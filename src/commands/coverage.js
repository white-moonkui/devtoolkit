'use strict';

const fs = require('fs');
const path = require('path');
const { runCommand } = require('../utils/process');
const { createSpinner, outputJson, formatSuccess, formatError } = require('../utils/logger');

/**
 * Detect coverage tool
 */
function detectCoverageTool() {
    const pkgPath = path.join(process.cwd(), 'package.json');

    if (fs.existsSync(pkgPath)) {
        const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
        const deps = { ...pkg.dependencies, ...pkg.devDependencies };

        if (deps.vitest) return { tool: 'vitest', runner: 'npx' };
        if (deps.jest) return { tool: 'jest', runner: 'npx' };
        if (deps.c8) return { tool: 'c8', runner: 'npx' };
        if (deps.nyc) return { tool: 'nyc', runner: 'npx' };
    }

    // Python
    if (fs.existsSync('pyproject.toml') || fs.existsSync('setup.cfg')) {
        return { tool: 'coverage.py', runner: 'python' };
    }

    return { tool: 'vitest', runner: 'npx' };
}

/**
 * Read coverage report
 */
function readCoverageReport(tool) {
    const reportPaths = {
        vitest: 'coverage/coverage-summary.json',
        jest: 'coverage/coverage-summary.json',
        c8: 'coverage/coverage-summary.json',
        nyc: 'coverage/coverage-summary.json',
        'coverage.py': 'coverage.json',
    };

    const reportPath = path.join(
        process.cwd(),
        reportPaths[tool] || 'coverage/coverage-summary.json'
    );

    if (!fs.existsSync(reportPath)) {
        return null;
    }

    return JSON.parse(fs.readFileSync(reportPath, 'utf8'));
}

/**
 * Coverage action
 */
async function coverageAction(options) {
    const spinner = createSpinner('Generating coverage...');
    spinner.start();

    try {
        const { tool, runner } = detectCoverageTool();
        const args = [];

        // Run coverage
        switch (tool) {
            case 'vitest':
                args.push('vitest', 'run', '--coverage');
                break;
            case 'jest':
                args.push('jest', '--coverage');
                break;
            case 'c8':
                args.push('c8', 'node', 'test.js');
                break;
            case 'nyc':
                args.push('nyc', 'jest');
                break;
            case 'coverage.py':
                args.push('-m', 'coverage', 'run', '-m', 'pytest');
                break;
        }

        spinner.text = `Running ${tool} with coverage...`;
        const result = await runCommand(runner, args, { stdio: 'inherit' });

        if (!result.success) {
            spinner.fail('Coverage run failed');
            process.exit(1);
        }

        // Read and display report
        if (tool !== 'coverage.py') {
            const report = readCoverageReport(tool);

            if (report) {
                const total = report.total || {};
                const lines = total.lines || {};
                const branches = total.branches || {};
                const functions = total.functions || {};

                console.log('\nCoverage Summary:');
                console.log(`  Lines:      ${lines.pct || 0}%`);
                console.log(`  Branches:   ${branches.pct || 0}%`);
                console.log(`  Functions:  ${functions.pct || 0}%`);

                // Check threshold
                if (options.threshold) {
                    const pct = lines.pct || 0;
                    if (pct < parseFloat(options.threshold)) {
                        spinner.fail(`Coverage ${pct}% is below threshold ${options.threshold}%`);
                        process.exit(1);
                    }
                }
            }
        }

        spinner.succeed('Coverage completed!');

        if (options.json) {
            const report = readCoverageReport(tool);
            outputJson(formatSuccess('Coverage completed', report));
        }
    } catch (error) {
        spinner.fail('Coverage failed');
        console.error(error.message);
        process.exit(1);
    }
}

module.exports = function (program) {
    program
        .command('coverage')
        .description('Generate coverage report')
        .option('--threshold <percent>', 'Minimum coverage threshold')
        .option('--json', 'JSON output')
        .action(coverageAction);
};
