'use strict';

const { runCommand, commandExists } = require('../utils/process');
const { createSpinner, outputJson, formatSuccess, formatError } = require('../utils/logger');

/**
 * Run Semgrep SAST scan
 */
async function runSemgrep(options) {
    if (!(await commandExists('semgrep'))) {
        console.warn('Semgrep not installed. Install: pip install semgrep');
        return null;
    }

    const args = ['--config', options.config || 'p/default', '--json'];

    return runCommand('semgrep', args, { spinner: true, spinnerText: 'Running Semgrep...' });
}

/**
 * Run Snyk dependency scan
 */
async function runSnyk(options) {
    if (!(await commandExists('snyk'))) {
        console.warn('Snyk not installed. Install: npm install -g snyk');
        return null;
    }

    const args = ['test', '--json', `--severity-threshold=${options.severity || 'high'}`];

    return runCommand('snyk', args, { spinner: true, spinnerText: 'Running Snyk...' });
}

/**
 * Run truffleHog secrets detection
 */
async function runTruffleHog(options) {
    if (!(await commandExists('trufflehog'))) {
        console.warn(
            'truffleHog not installed. See: https://github.com/trufflesecurity/trufflehog'
        );
        return null;
    }

    const args = ['git', 'file://.', '--json', '--only-verified'];

    return runCommand('trufflehog', args, { spinner: true, spinnerText: 'Running truffleHog...' });
}

/**
 * Run npm audit
 */
async function runNpmAudit(options) {
    const args = ['audit', '--json'];

    return runCommand('npm', args, { spinner: true, spinnerText: 'Running npm audit...' });
}

/**
 * Security scan action
 */
async function securityAction(options) {
    const spinner = createSpinner('Running security scans...');
    spinner.start();

    const results = {};

    try {
        // SAST - Semgrep
        if (options.sast || options.all) {
            spinner.text = 'Running SAST (Semgrep)...';
            results.semgrep = await runSemgrep(options);
        }

        // SCA - Snyk or npm audit
        if (options.sca || options.all) {
            spinner.text = 'Running SCA (Snyk/npm audit)...';
            if (await commandExists('snyk')) {
                results.snyk = await runSnyk(options);
            } else {
                results.npmAudit = await runNpmAudit(options);
            }
        }

        // Secrets - truffleHog
        if (options.secrets || options.all) {
            spinner.text = 'Running secrets detection (truffleHog)...';
            results.trufflehog = await runTruffleHog(options);
        }

        spinner.succeed('Security scans completed!');

        if (options.json) {
            outputJson(formatSuccess('Security scans completed', results));
        }
    } catch (error) {
        spinner.fail('Security scan failed');
        console.error(error.message);
        process.exit(1);
    }
}

module.exports = function (program) {
    program
        .command('security')
        .description('Run security scans')
        .option('--sast', 'SAST scan (Semgrep)')
        .option('--sca', 'SCA scan (Snyk/npm audit)')
        .option('--secrets', 'Secrets detection (truffleHog)')
        .option('--all', 'Run all scans')
        .option('--config <name>', 'Semgrep config', 'p/default')
        .option('--severity <level>', 'Severity threshold', 'high')
        .option('--json', 'JSON output')
        .action(securityAction);
};
