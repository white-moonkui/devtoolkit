'use strict';

const path = require('path');
const chalk = require('chalk');
const debug = require('debug')('devtoolkit:plugins');
const { HookRegistry } = require('./HookRegistry');

class PluginManager {
    constructor() {
        this.plugins = new Map();
        this.hooks = new HookRegistry();
        this.commands = [];
    }

    /**
     * Load plugins from config array
     */
    async loadPlugins(pluginNames) {
        if (!pluginNames || !Array.isArray(pluginNames)) {
            return;
        }

        for (const name of pluginNames) {
            try {
                await this.loadPlugin(name);
            } catch (error) {
                console.warn(
                    chalk.yellow(`Warning: Failed to load plugin '${name}': ${error.message}`)
                );
            }
        }
    }

    /**
     * Load a single plugin
     */
    async loadPlugin(name) {
        debug('Loading plugin: %s', name);

        let pluginPath;
        try {
            pluginPath = name.startsWith('.')
                ? path.resolve(process.cwd(), name)
                : require.resolve(name);
        } catch {
            throw new Error(`Plugin not found: ${name}`);
        }

        const plugin = require(pluginPath);
        const pluginInstance = plugin.default || plugin;

        // Validate plugin interface
        if (!pluginInstance.name || typeof pluginInstance.register !== 'function') {
            throw new Error(`Invalid plugin: missing 'name' or 'register' method`);
        }

        // Create scoped context
        const context = this.createPluginContext(pluginInstance);

        // Initialize plugin
        await pluginInstance.register(context);
        this.plugins.set(pluginInstance.name, pluginInstance);

        debug('Plugin loaded: %s v%s', pluginInstance.name, pluginInstance.version || '?');
    }

    /**
     * Create plugin context with scoped APIs
     */
    createPluginContext(plugin) {
        const logger = require('debug')(`devtoolkit:${plugin.name}`);

        return {
            registerCommand: (name, description, action, options = {}) => {
                this.commands.push({
                    name,
                    description,
                    action,
                    options,
                    plugin: plugin.name,
                });
            },
            registerHook: (hookName, handler, priority = 10) => {
                this.hooks.register(hookName, handler, priority);
            },
            emit: (event, ...args) => {
                return this.hooks.execute(event, ...args);
            },
            on: (event, handler, priority = 10) => {
                this.hooks.register(event, handler, priority);
            },
            getLogger: () => logger,
            getConfig: () => plugin.config || {},
        };
    }

    /**
     * Register plugin commands to Commander program
     */
    registerCommands(program) {
        for (const cmd of this.commands) {
            const command = program
                .command(cmd.name)
                .description(`${cmd.description} ${chalk.gray(`[${cmd.plugin}]`)}`)
                .action(cmd.action);

            // Add options if defined
            if (cmd.options && Array.isArray(cmd.options)) {
                for (const opt of cmd.options) {
                    command.option(opt.flags, opt.description, opt.defaultValue);
                }
            }
        }
    }

    /**
     * Get loaded plugin by name
     */
    getPlugin(name) {
        return this.plugins.get(name);
    }

    /**
     * List all loaded plugins
     */
    listPlugins() {
        return Array.from(this.plugins.entries()).map(([name, plugin]) => ({
            name,
            version: plugin.version || 'unknown',
            description: plugin.description || '',
        }));
    }

    /**
     * Execute hooks for a specific event
     */
    async executeHooks(event, context = {}) {
        return this.hooks.execute(event, context);
    }
}

module.exports = { PluginManager };
