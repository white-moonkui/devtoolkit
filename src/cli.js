'use strict';

const { Command } = require('commander');
const chalk = require('chalk');
const { loadConfig } = require('./config');
const { PluginManager } = require('./plugins/PluginManager');

// Import commands
const initCommand = require('./commands/init');
const testCommand = require('./commands/test');
const lintCommand = require('./commands/lint');
const securityCommand = require('./commands/security');
const coverageCommand = require('./commands/coverage');
const evolutionCommand = require('./commands/evolution');
const aiCommand = require('./commands/ai');
const ciCommand = require('./commands/ci');
const checkCommand = require('./commands/check');

/**
 * Main CLI entry point
 */
async function run() {
    const program = new Command();
    const pluginManager = new PluginManager();

    program
        .name('devtoolkit')
        .description('DevToolkit 2.0 - Modern developer toolkit')
        .version('2.0.0')
        .option('-v, --verbose', 'Verbose output')
        .option('--json', 'JSON output format')
        .option('--no-color', 'Disable colors');

    // Register core commands
    initCommand(program);
    testCommand(program);
    lintCommand(program);
    securityCommand(program);
    coverageCommand(program);
    evolutionCommand(program);
    aiCommand(program);
    ciCommand(program);
    checkCommand(program);

    // Load plugins and config
    try {
        const config = await loadConfig();
        await pluginManager.loadPlugins(config.plugins || []);
        pluginManager.registerCommands(program);
    } catch (error) {
        // Config loading is optional for some commands
        if (process.env.DEBUG) {
            console.error(chalk.yellow('Warning:'), error.message);
        }
    }

    // Global error handler
    program.configureOutput({
        writeErr: str => process.stderr.write(chalk.red(str)),
    });

    await program.parseAsync(process.argv);
}

module.exports = { run };
