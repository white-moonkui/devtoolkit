'use strict';

const { cosmiconfig } = require('cosmiconfig');
const path = require('path');

const MODULE_NAME = 'devtoolkit';

const explorer = cosmiconfig(MODULE_NAME, {
    searchPlaces: [
        'package.json',
        `.${MODULE_NAME}rc`,
        `.${MODULE_NAME}rc.json`,
        `.${MODULE_NAME}rc.yaml`,
        `.${MODULE_NAME}rc.yml`,
        `.${MODULE_NAME}rc.js`,
        `.${MODULE_NAME}rc.cjs`,
        `${MODULE_NAME}.config.js`,
        `${MODULE_NAME}.config.cjs`,
        `.config/${MODULE_NAME}.yml`,
        `.config/${MODULE_NAME}.json`,
    ],
    searchStrategy: 'project',
});

// Default configuration
const DEFAULTS = {
    plugins: [],
    test: {
        framework: 'auto',
        patterns: {
            python: 'test_*.py',
            javascript: '**/*.test.{js,ts,jsx,tsx}',
            e2e: '**/*.spec.{js,ts}',
        },
        coverage: {
            threshold: 80,
            exclude: ['node_modules', 'dist', 'build', 'coverage'],
        },
    },
    lint: {
        extensions: ['.js', '.ts', '.jsx', '.tsx', '.py'],
        fix: false,
    },
    security: {
        severity: 'high',
        scanners: ['semgrep', 'trufflehog'],
    },
    evolution: {
        review: {
            required: true,
            frequency: 'daily',
        },
        sync: {
            auto: true,
            strategy: 'merge',
        },
    },
    ai: {
        provider: 'openai',
        features: {
            codeGeneration: true,
            testGeneration: true,
            codeReview: true,
        },
    },
};

/**
 * Deep merge utility
 */
function deepMerge(target, source) {
    const result = { ...target };

    for (const key of Object.keys(source)) {
        if (
            source[key] &&
            typeof source[key] === 'object' &&
            !Array.isArray(source[key]) &&
            target[key] &&
            typeof target[key] === 'object'
        ) {
            result[key] = deepMerge(target[key], source[key]);
        } else {
            result[key] = source[key];
        }
    }

    return result;
}

/**
 * Load configuration with defaults
 */
async function loadConfig(searchFrom) {
    try {
        const result = await explorer.search(searchFrom);

        if (!result || result.isEmpty) {
            return DEFAULTS;
        }

        return deepMerge(DEFAULTS, result.config);
    } catch (error) {
        return DEFAULTS;
    }
}

/**
 * Get config for specific module
 */
async function getModuleConfig(moduleName) {
    const config = await loadConfig();
    return config[moduleName] || {};
}

module.exports = {
    loadConfig,
    getModuleConfig,
    DEFAULTS,
    explorer,
};
