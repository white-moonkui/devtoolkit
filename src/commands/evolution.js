'use strict';

const fs = require('fs').promises;
const path = require('path');
const chalk = require('chalk');
const { createSpinner, outputJson, formatSuccess, formatError } = require('../utils/logger');

const EVOLUTION_FILE = '.devtoolkit/evolution.json';

/**
 * Load errors from evolution file
 */
async function loadErrors() {
    try {
        const content = await fs.readFile(EVOLUTION_FILE, 'utf8');
        return JSON.parse(content);
    } catch {
        return [];
    }
}

/**
 * Save errors to evolution file
 */
async function saveErrors(errors) {
    await fs.mkdir('.devtoolkit', { recursive: true });
    await fs.writeFile(EVOLUTION_FILE, JSON.stringify(errors, null, 2));
}

/**
 * Generate unique ID
 */
function generateId() {
    const now = new Date();
    const timestamp = now.toISOString().replace(/[-:T]/g, '').slice(0, 14);
    const random = Math.random().toString(36).slice(2, 6);
    return `evo_${timestamp}_${random}`;
}

/**
 * Add error
 */
async function addError(options) {
    const spinner = createSpinner('Adding error...');
    spinner.start();

    try {
        const errors = await loadErrors();

        const newError = {
            id: generateId(),
            type: options.type || 'dev',
            category: options.category || 'general',
            summary: options.summary || options.message || 'Unknown error',
            error: {
                message: options.message || options.summary || '',
                file: options.file || '',
                line: options.line || '',
            },
            solution: {
                description: options.solution || '',
                verified: false,
            },
            metadata: {
                frequency: 1,
                status: 'new',
                reviewed: false,
                timestamp: new Date().toISOString(),
                project: path.basename(process.cwd()),
            },
        };

        // Check for duplicates
        const existing = errors.find(
            e => e.error.message === newError.error.message && e.type === newError.type
        );

        if (existing) {
            existing.metadata.frequency++;
            existing.metadata.lastSeen = new Date().toISOString();
            spinner.succeed(`Updated existing error (frequency: ${existing.metadata.frequency})`);
        } else {
            errors.push(newError);
            spinner.succeed('Error added successfully');
        }

        await saveErrors(errors);

        if (options.json) {
            outputJson(formatSuccess('Error recorded', newError));
        }
    } catch (error) {
        spinner.fail('Failed to add error');
        console.error(error.message);
        process.exit(1);
    }
}

/**
 * List errors
 */
async function listErrors(options) {
    try {
        let errors = await loadErrors();

        // Filter by type
        if (options.type) {
            errors = errors.filter(e => e.type === options.type);
        }

        // Filter by status
        if (options.new) {
            errors = errors.filter(e => e.metadata.status === 'new' || !e.metadata.reviewed);
        }

        // Limit
        const limit = parseInt(options.limit) || 20;
        errors = errors.slice(0, limit);

        if (errors.length === 0) {
            console.log(chalk.green('No errors found!'));
            return;
        }

        if (options.json) {
            outputJson(formatSuccess('Errors listed', errors));
            return;
        }

        console.log(chalk.cyan(`\nError Evolution (${errors.length} entries)\n`));
        console.log('='.repeat(60));

        for (const error of errors) {
            const typePrefix =
                error.type === 'test'
                    ? chalk.yellow('[TEST]')
                    : error.type === 'runtime'
                      ? chalk.red('[RUNTIME]')
                      : chalk.blue('[DEV]');

            const statusIcon = error.metadata.reviewed ? '✓' : '○';
            const freq = error.metadata.frequency > 1 ? ` (×${error.metadata.frequency})` : '';

            console.log(
                `${statusIcon} ${typePrefix} [${error.category}] ${error.summary.slice(0, 50)}${freq}`
            );
            console.log(`  ID: ${error.id} | Status: ${error.metadata.status}`);
        }

        const unreviewed = errors.filter(e => !e.metadata.reviewed).length;
        if (unreviewed > 0) {
            console.log(
                chalk.yellow(
                    `\n⚠ ${unreviewed} unreviewed errors. Run: devtoolkit evolution review`
                )
            );
        }
    } catch (error) {
        console.error('Failed to list errors:', error.message);
        process.exit(1);
    }
}

/**
 * Review errors (forced review mechanism)
 */
async function reviewErrors(options) {
    try {
        const errors = await loadErrors();

        // Get unreviewed errors
        let unreviewed = errors.filter(e => !e.metadata.reviewed);

        if (options.new) {
            unreviewed = unreviewed.filter(e => e.metadata.status === 'new');
        }

        if (unreviewed.length === 0) {
            console.log(chalk.green('No unreviewed errors! All caught up.'));
            return;
        }

        console.log(chalk.cyan(`\n⚠ FORCED REVIEW: ${unreviewed.length} errors to review\n`));
        console.log('='.repeat(60));

        // Group by type
        const testErrors = unreviewed.filter(e => e.type === 'test');
        const devErrors = unreviewed.filter(e => e.type !== 'test');

        if (testErrors.length > 0) {
            console.log(chalk.yellow(`\nTest Issues (${testErrors.length}):`));
            for (const error of testErrors) {
                console.log(`  [${error.category}] ${error.summary.slice(0, 60)}`);
            }
        }

        if (devErrors.length > 0) {
            console.log(chalk.blue(`\nDevelopment Issues (${devErrors.length}):`));
            for (const error of devErrors) {
                console.log(`  [${error.category}] ${error.summary.slice(0, 60)}`);
            }
        }

        // Mark as reviewed
        for (const error of unreviewed) {
            error.metadata.reviewed = true;
        }

        await saveErrors(errors);

        console.log(chalk.green(`\n✓ Marked ${unreviewed.length} errors as reviewed`));
        console.log('Run with --details <id> to see error details');
    } catch (error) {
        console.error('Failed to review errors:', error.message);
        process.exit(1);
    }
}

/**
 * Search errors
 */
async function searchErrors(keyword, options) {
    try {
        const errors = await loadErrors();

        const results = errors.filter(error => {
            const searchText =
                `${error.summary} ${error.error.message} ${error.solution.description}`.toLowerCase();
            return searchText.includes(keyword.toLowerCase());
        });

        if (results.length === 0) {
            console.log(chalk.yellow(`No errors found matching "${keyword}"`));
            return;
        }

        if (options.json) {
            outputJson(formatSuccess('Search results', results));
            return;
        }

        console.log(chalk.cyan(`\nFound ${results.length} errors matching "${keyword}"\n`));

        for (const error of results) {
            console.log(`[${error.type}] ${error.summary.slice(0, 60)}`);
            if (error.solution.description) {
                console.log(chalk.green(`  Solution: ${error.solution.description.slice(0, 80)}`));
            }
            console.log('');
        }
    } catch (error) {
        console.error('Search failed:', error.message);
        process.exit(1);
    }
}

/**
 * Show error details
 */
async function showError(errorId) {
    try {
        const errors = await loadErrors();

        const error = errors.find(e => e.id === errorId);

        if (!error) {
            console.log(chalk.red(`Error not found: ${errorId}`));
            return;
        }

        console.log(chalk.cyan('\nError Details\n'));
        console.log('='.repeat(60));
        console.log(`ID:         ${error.id}`);
        console.log(`Type:       ${error.type}`);
        console.log(`Category:   ${error.category}`);
        console.log(`Status:     ${error.metadata.status}`);
        console.log(`Frequency:  ${error.metadata.frequency}`);
        console.log(`Reviewed:   ${error.metadata.reviewed ? 'Yes' : 'No'}`);
        console.log(`Timestamp:  ${error.metadata.timestamp}`);
        console.log(`Project:    ${error.metadata.project}`);

        console.log(chalk.yellow('\nSummary:'));
        console.log(`  ${error.summary}`);

        console.log(chalk.red('\nError:'));
        console.log(`  ${error.error.message}`);
        if (error.error.file) {
            console.log(`  File: ${error.error.file}:${error.error.line || '?'}`);
        }

        if (error.solution.description) {
            console.log(chalk.green('\nSolution:'));
            console.log(`  ${error.solution.description}`);
            console.log(`  Verified: ${error.solution.verified ? 'Yes' : 'No'}`);
        }
    } catch (error) {
        console.error('Failed to show error:', error.message);
        process.exit(1);
    }
}

/**
 * Analyze error patterns
 */
async function analyzeErrors(options) {
    try {
        const errors = await loadErrors();

        if (errors.length === 0) {
            console.log(chalk.green('No errors to analyze'));
            return;
        }

        // Group by category
        const categories = {};
        const types = { test: 0, dev: 0, runtime: 0 };

        for (const error of errors) {
            categories[error.category] = (categories[error.category] || 0) + 1;
            types[error.type] = (types[error.type] || 0) + 1;
        }

        // Sort categories by frequency
        const sortedCategories = Object.entries(categories).sort((a, b) => b[1] - a[1]);

        if (options.json) {
            outputJson(
                formatSuccess('Analysis complete', {
                    total: errors.length,
                    types,
                    categories,
                    topCategories: sortedCategories.slice(0, 10),
                })
            );
            return;
        }

        console.log(chalk.cyan('\nError Pattern Analysis\n'));
        console.log('='.repeat(60));

        console.log(chalk.yellow('\nBy Type:'));
        console.log(`  Test:    ${types.test}`);
        console.log(`  Dev:     ${types.dev}`);
        console.log(`  Runtime: ${types.runtime}`);

        console.log(chalk.yellow('\nTop Categories:'));
        for (const [category, count] of sortedCategories.slice(0, 10)) {
            console.log(`  ${category}: ${count}`);
        }

        // Most frequent errors
        const frequent = errors
            .filter(e => e.metadata.frequency > 1)
            .sort((a, b) => b.metadata.frequency - a.metadata.frequency)
            .slice(0, 5);

        if (frequent.length > 0) {
            console.log(chalk.red('\nMost Frequent Errors:'));
            for (const error of frequent) {
                console.log(`  ×${error.metadata.frequency} ${error.summary.slice(0, 50)}`);
            }
        }

        // Unresolved errors
        const unresolved = errors.filter(e => !e.solution.description).length;
        if (unresolved > 0) {
            console.log(chalk.yellow(`\n⚠ ${unresolved} errors without solutions`));
        }
    } catch (error) {
        console.error('Analysis failed:', error.message);
        process.exit(1);
    }
}

/**
 * Sync errors with shared file
 */
async function syncErrors(options) {
    const spinner = createSpinner('Syncing errors...');
    spinner.start();

    try {
        const localErrors = await loadErrors();
        const sharedPath = process.env.DEVTOOLKIT_SHARED_EVO || '.devtoolkit/shared-evolution.json';

        if (options.pull) {
            // Pull from shared
            try {
                const sharedContent = await fs.readFile(sharedPath, 'utf8');
                const sharedErrors = JSON.parse(sharedContent);

                // Merge (avoid duplicates)
                const merged = [...localErrors];
                for (const shared of sharedErrors) {
                    if (!merged.find(e => e.id === shared.id)) {
                        merged.push(shared);
                    }
                }

                await saveErrors(merged);
                spinner.succeed(`Pulled ${sharedErrors.length} errors from shared`);
            } catch {
                spinner.info('No shared file found');
            }
        } else if (options.push) {
            // Push to shared
            await fs.writeFile(sharedPath, JSON.stringify(localErrors, null, 2));
            spinner.succeed(`Pushed ${localErrors.length} errors to shared`);
        } else {
            // Show status
            spinner.stop();
            console.log(chalk.cyan('\nEvolution Sync Status\n'));
            console.log(`Local errors: ${localErrors.length}`);

            try {
                const sharedContent = await fs.readFile(sharedPath, 'utf8');
                const sharedErrors = JSON.parse(sharedContent);
                console.log(`Shared errors: ${sharedErrors.length}`);
            } catch {
                console.log('Shared file: Not found');
            }
        }
    } catch (error) {
        spinner.fail('Sync failed');
        console.error(error.message);
        process.exit(1);
    }
}

module.exports = function (program) {
    const evo = program.command('evolution').alias('evo').description('Error evolution management');

    // Add error
    evo.command('add')
        .description('Add a new error')
        .requiredOption('-m, --message <message>', 'Error message')
        .option('-t, --type <type>', 'Error type (test/dev/runtime)', 'dev')
        .option('-c, --category <category>', 'Error category', 'general')
        .option('-s, --summary <summary>', 'Short summary')
        .option('--file <file>', 'Source file')
        .option('--line <line>', 'Line number')
        .option('--solution <solution>', 'Solution description')
        .option('--json', 'JSON output')
        .action(addError);

    // List errors
    evo.command('list')
        .description('List all errors')
        .option('-t, --type <type>', 'Filter by type')
        .option('-n, --new', 'Show only new/unreviewed')
        .option('-l, --limit <number>', 'Limit results', '20')
        .option('--json', 'JSON output')
        .action(listErrors);

    // Review errors (forced review)
    evo.command('review')
        .description('Review unreviewed errors (forced review)')
        .option('-n, --new', 'Only review new errors')
        .action(reviewErrors);

    // Search errors
    evo.command('search')
        .description('Search errors by keyword')
        .argument('<keyword>', 'Search keyword')
        .option('--json', 'JSON output')
        .action(searchErrors);

    // Show error details
    evo.command('show')
        .description('Show error details')
        .argument('<id>', 'Error ID')
        .action(showError);

    // Analyze patterns
    evo.command('analyze')
        .description('Analyze error patterns')
        .option('--json', 'JSON output')
        .action(analyzeErrors);

    // Sync
    evo.command('sync')
        .description('Sync errors with shared file')
        .option('--pull', 'Pull from shared')
        .option('--push', 'Push to shared')
        .option('--status', 'Show sync status')
        .action(syncErrors);
};
