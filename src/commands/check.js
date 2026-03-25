'use strict';

const chalk = require('chalk');
const { createSpinner, outputJson, formatSuccess, formatError } = require('../utils/logger');
const { runCommand } = require('../utils/process');

/**
 * Run all checks
 */
async function checkAction(options) {
    const spinner = createSpinner('Running all checks...');
    spinner.start();

    const results = {
        lint: { passed: false },
        test: { passed: false },
        security: { passed: false },
        evolution: { passed: false },
    };

    try {
        // Lint check
        if (!options.skipLint) {
            spinner.text = 'Running lint...';
            const lintResult = await runCommand('node', [
                path.join(__dirname, '..', '..', 'bin', 'devtoolkit.js'),
                'lint',
                '--json',
            ]);

            results.lint.passed = lintResult.success;
            results.lint.output = lintResult.stdout;
        }

        // Test check
        if (!options.skipTest) {
            spinner.text = 'Running tests...';
            const testResult = await runCommand('node', [
                path.join(__dirname, '..', '..', 'bin', 'devtoolkit.js'),
                'test',
                '--json',
            ]);

            results.test.passed = testResult.success;
            results.test.output = testResult.stdout;
        }

        // Security check
        if (!options.skipSecurity) {
            spinner.text = 'Running security scan...';
            const securityResult = await runCommand('node', [
                path.join(__dirname, '..', '..', 'bin', 'devtoolkit.js'),
                'security',
                '--all',
                '--json',
            ]);

            results.security.passed = securityResult.success;
            results.security.output = securityResult.stdout;
        }

        // Evolution check (review)
        if (!options.skipEvolution) {
            spinner.text = 'Checking evolution...';
            try {
                const fs = require('fs');
                const evoPath = '.devtoolkit/evolution.json';

                if (fs.existsSync(evoPath)) {
                    const errors = JSON.parse(fs.readFileSync(evoPath, 'utf8'));
                    const unreviewed = errors.filter(e => !e.metadata?.reviewed);

                    results.evolution.passed = true;
                    results.evolution.unreviewed = unreviewed.length;

                    if (unreviewed.length > 0) {
                        spinner.warn(`${unreviewed.length} unreviewed errors`);
                    }
                } else {
                    results.evolution.passed = true;
                }
            } catch {
                results.evolution.passed = true;
            }
        }

        // Summary
        const allPassed =
            results.lint.passed &&
            results.test.passed &&
            results.security.passed &&
            results.evolution.passed;

        if (allPassed) {
            spinner.succeed('All checks passed!');
        } else {
            spinner.fail('Some checks failed');

            console.log('\nCheck Results:');
            console.log(`  Lint:      ${results.lint.passed ? chalk.green('✓') : chalk.red('✗')}`);
            console.log(`  Test:      ${results.test.passed ? chalk.green('✓') : chalk.red('✗')}`);
            console.log(
                `  Security:  ${results.security.passed ? chalk.green('✓') : chalk.red('✗')}`
            );
            console.log(
                `  Evolution: ${results.evolution.passed ? chalk.green('✓') : chalk.red('✗')}`
            );

            process.exit(1);
        }

        if (options.json) {
            outputJson(formatSuccess('Checks completed', results));
        }
    } catch (error) {
        spinner.fail('Check execution failed');
        console.error(error.message);
        process.exit(1);
    }
}

const path = require('path');

module.exports = function (program) {
    program
        .command('check')
        .description('Run all checks (lint, test, security, evolution)')
        .option('--skip-lint', 'Skip lint check')
        .option('--skip-test', 'Skip test check')
        .option('--skip-security', 'Skip security check')
        .option('--skip-evolution', 'Skip evolution check')
        .option('--json', 'JSON output')
        .action(checkAction);
};
