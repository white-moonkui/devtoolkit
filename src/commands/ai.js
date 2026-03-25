'use strict';

const fs = require('fs');
const path = require('path');
const chalk = require('chalk');
const { createSpinner, outputJson, formatSuccess } = require('../utils/logger');

/**
 * Read file content
 */
function readFileContent(filePath) {
    if (!fs.existsSync(filePath)) {
        throw new Error(`File not found: ${filePath}`);
    }
    return fs.readFileSync(filePath, 'utf8');
}

/**
 * Get uncovered lines from coverage report
 */
function getUncoveredLines(filePath) {
    const coveragePath = path.join(process.cwd(), 'coverage', 'coverage-summary.json');

    if (!fs.existsSync(coveragePath)) {
        return [];
    }

    const coverage = JSON.parse(fs.readFileSync(coveragePath, 'utf8'));
    const fileCoverage = coverage[filePath];

    if (!fileCoverage || !fileCoverage.uncoveredLines) {
        return [];
    }

    return fileCoverage.uncoveredLines;
}

/**
 * Detect test framework
 */
function detectTestFramework() {
    const pkgPath = path.join(process.cwd(), 'package.json');

    if (fs.existsSync(pkgPath)) {
        const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
        const deps = { ...pkg.dependencies, ...pkg.devDependencies };

        if (deps.vitest) return 'vitest';
        if (deps.jest) return 'jest';
        if (deps['@playwright/test']) return 'playwright';
    }

    if (fs.existsSync('pytest.ini') || fs.existsSync('pyproject.toml')) {
        return 'pytest';
    }

    return 'jest';
}

/**
 * Generate test prompt
 */
function generateTestPrompt(content, filePath, framework, uncovered) {
    return `
Generate ${framework} tests for the following code in ${filePath}.

${uncovered.length > 0 ? `Focus on these uncovered lines: ${uncovered.join(', ')}` : ''}

Requirements:
- Use AAA pattern (Arrange, Act, Assert)
- Cover main functionality paths
- Include edge cases and error handling
- Generate 5-8 focused test cases
- Use realistic test data

Code:
\`\`\`
${content}
\`\`\`
`.trim();
}

/**
 * Generate review prompt
 */
function generateReviewPrompt(content, filePath) {
    return `
Review the following code in ${filePath} for:
- Bugs and logic errors
- Security vulnerabilities
- Performance issues
- Code style and best practices
- Missing error handling

Provide specific suggestions with line references.

Code:
\`\`\`
${content}
\`\`\`
`.trim();
}

/**
 * AI generate tests action
 */
async function generateTestsAction(filePath, options) {
    const spinner = createSpinner('Generating tests...');
    spinner.start();

    try {
        const content = readFileContent(filePath);
        const framework = options.framework || detectTestFramework();
        const uncovered = getUncoveredLines(filePath);

        const prompt = generateTestPrompt(content, filePath, framework, uncovered);

        spinner.text = 'AI test generation...';

        // Check for available AI tool
        const hasOpenAI = !!process.env.OPENAI_API_KEY;
        const hasCopilot = !!process.env.GITHUB_TOKEN;

        if (!hasOpenAI && !hasCopilot) {
            spinner.warn('No AI API key found. Set OPENAI_API_KEY or GITHUB_TOKEN');

            if (options.prompt) {
                console.log(chalk.cyan('\nGenerated Prompt:\n'));
                console.log(prompt);
            }
            return;
        }

        // For now, output the prompt (actual AI integration would go here)
        spinner.succeed('Test generation prompt created');

        if (options.prompt || options.json) {
            const result = {
                filePath,
                framework,
                uncovered,
                prompt,
            };

            if (options.json) {
                outputJson(formatSuccess('Test generation ready', result));
            } else {
                console.log(chalk.cyan('\nUse this prompt with your AI tool:\n'));
                console.log(prompt);
            }
        }
    } catch (error) {
        spinner.fail('Test generation failed');
        console.error(error.message);
        process.exit(1);
    }
}

/**
 * AI review action
 */
async function reviewAction(filePath, options) {
    const spinner = createSpinner('Preparing code review...');
    spinner.start();

    try {
        const content = readFileContent(filePath);
        const prompt = generateReviewPrompt(content, filePath);

        spinner.succeed('Code review prompt created');

        if (options.prompt || options.json) {
            const result = {
                filePath,
                prompt,
            };

            if (options.json) {
                outputJson(formatSuccess('Code review ready', result));
            } else {
                console.log(chalk.cyan('\nUse this prompt with your AI tool:\n'));
                console.log(prompt);
            }
        }
    } catch (error) {
        spinner.fail('Code review failed');
        console.error(error.message);
        process.exit(1);
    }
}

/**
 * AI analyze error action
 */
async function analyzeErrorAction(errorMessage, options) {
    const spinner = createSpinner('Analyzing error...');
    spinner.start();

    const prompt = `
Analyze the following error and provide:
1. Root cause explanation
2. Common scenarios that cause this error
3. Step-by-step fix instructions
4. Prevention strategies

Error:
${errorMessage}
`.trim();

    spinner.succeed('Error analysis prompt created');

    if (options.json) {
        outputJson(formatSuccess('Error analysis ready', { errorMessage, prompt }));
    } else {
        console.log(chalk.cyan('\nUse this prompt with your AI tool:\n'));
        console.log(prompt);
    }
}

module.exports = function (program) {
    const ai = program.command('ai').description('AI-powered features');

    // Generate tests
    ai.command('test')
        .description('Generate tests using AI')
        .argument('<file>', 'Source file path')
        .option('-f, --framework <name>', 'Test framework')
        .option('--uncovered', 'Focus on uncovered lines')
        .option('--prompt', 'Show generated prompt')
        .option('--json', 'JSON output')
        .action(generateTestsAction);

    // Code review
    ai.command('review')
        .description('AI code review')
        .argument('<file>', 'Source file path')
        .option('--prompt', 'Show generated prompt')
        .option('--json', 'JSON output')
        .action(reviewAction);

    // Analyze error
    ai.command('analyze')
        .description('Analyze error message')
        .argument('<message>', 'Error message')
        .option('--json', 'JSON output')
        .action(analyzeErrorAction);
};
