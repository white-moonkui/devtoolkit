'use strict';

const chalk = require('chalk');
const ora = require('ora').default || require('ora');

/**
 * Create a namespaced logger
 */
function createLogger(namespace) {
    const prefix = namespace ? `[${namespace}]` : '';

    return {
        debug: (...args) => {
            if (process.env.DEBUG) {
                console.error(chalk.gray(prefix), ...args);
            }
        },
        info: (...args) => {
            console.error(chalk.cyan('ℹ'), prefix, ...args);
        },
        success: (...args) => {
            console.error(chalk.green('✔'), prefix, ...args);
        },
        warn: (...args) => {
            console.error(chalk.yellow('⚠'), prefix, ...args);
        },
        error: (...args) => {
            console.error(chalk.red('✖'), prefix, ...args);
        },
    };
}

/**
 * Create a spinner with lifecycle methods
 */
function createSpinner(text) {
    return ora({
        text,
        color: 'cyan',
        spinner: 'dots',
    });
}

/**
 * Output data to stdout (for piping)
 */
function outputData(data) {
    const output = typeof data === 'string' ? data : JSON.stringify(data, null, 2);
    process.stdout.write(output);
}

/**
 * Output status to stderr (for human consumption)
 */
function outputStatus(...args) {
    console.error(...args);
}

/**
 * Output JSON data
 */
function outputJson(data) {
    process.stdout.write(JSON.stringify(data, null, 2));
}

/**
 * Format success message
 */
function formatSuccess(message, data = null) {
    const result = { success: true, message };
    if (data) {
        result.data = data;
    }
    return result;
}

/**
 * Format error message
 */
function formatError(message, error = null) {
    const result = { success: false, message };
    if (error) {
        result.error = error.message || error;
    }
    return result;
}

module.exports = {
    createLogger,
    createSpinner,
    outputData,
    outputStatus,
    outputJson,
    formatSuccess,
    formatError,
};
