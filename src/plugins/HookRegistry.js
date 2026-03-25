'use strict';

const debug = require('debug')('devtoolkit:hooks');

class HookRegistry {
    constructor() {
        this.hooks = new Map();
    }

    /**
     * Register a hook handler
     * @param {string} hookName - e.g., 'before:test', 'after:lint'
     * @param {function} handler - Async function
     * @param {number} priority - Lower = runs first (default: 10)
     */
    register(hookName, handler, priority = 10) {
        if (typeof handler !== 'function') {
            throw new Error('Hook handler must be a function');
        }

        if (!this.hooks.has(hookName)) {
            this.hooks.set(hookName, []);
        }

        this.hooks.get(hookName).push({ handler, priority });

        // Sort by priority
        this.hooks.get(hookName).sort((a, b) => a.priority - b.priority);

        debug('Registered hook: %s (priority: %d)', hookName, priority);
    }

    /**
     * Unregister a hook handler
     */
    unregister(hookName, handler) {
        if (!this.hooks.has(hookName)) {
            return false;
        }

        const handlers = this.hooks.get(hookName);
        const index = handlers.findIndex(h => h.handler === handler);

        if (index !== -1) {
            handlers.splice(index, 1);
            debug('Unregistered hook: %s', hookName);
            return true;
        }

        return false;
    }

    /**
     * Execute all handlers for a hook
     * @param {string} hookName
     * @param {Object} context - Passed to each handler
     * @returns {Promise<Array>} - Results from all handlers
     */
    async execute(hookName, context = {}) {
        const handlers = this.hooks.get(hookName) || [];

        if (handlers.length === 0) {
            debug('No handlers for hook: %s', hookName);
            return [];
        }

        debug('Executing hook: %s (%d handlers)', hookName, handlers.length);

        const results = [];

        for (const { handler, priority } of handlers) {
            try {
                const result = await handler(context);
                results.push({ success: true, result, priority });
            } catch (error) {
                debug('Hook handler failed: %s - %s', hookName, error.message);
                results.push({ success: false, error: error.message, priority });

                // Stop execution on error (can be made configurable)
                throw new Error(
                    `Hook '${hookName}' failed at priority ${priority}: ${error.message}`
                );
            }
        }

        return results;
    }

    /**
     * Check if a hook has handlers
     */
    hasHandlers(hookName) {
        return (this.hooks.get(hookName) || []).length > 0;
    }

    /**
     * List all registered hooks
     */
    listHooks() {
        const result = {};
        for (const [name, handlers] of this.hooks.entries()) {
            result[name] = handlers.length;
        }
        return result;
    }

    /**
     * Clear all hooks
     */
    clear() {
        this.hooks.clear();
    }
}

module.exports = { HookRegistry };
