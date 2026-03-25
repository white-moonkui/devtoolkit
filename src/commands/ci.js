'use strict';

const fs = require('fs').promises;
const path = require('path');
const chalk = require('chalk');
const { createSpinner, outputJson, formatSuccess } = require('../utils/logger');

// GitHub Actions workflow templates
const WORKFLOWS = {
    node: `name: Node.js CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

concurrency:
  group: \${{ github.workflow }}-\${{ github.ref }}
  cancel-in-progress: true

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
      - run: npm ci
      - run: devtoolkit lint

  test:
    needs: lint
    runs-on: ubuntu-latest
    strategy:
      matrix:
        node-version: [18, 20]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: \${{ matrix.node-version }}
          cache: 'npm'
      - run: npm ci
      - run: devtoolkit test --coverage
      - uses: codecov/codecov-action@v4
        if: always()
        with:
          files: ./coverage/lcov.info

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      - run: npm ci
      - run: devtoolkit security --all
`,

    python: `name: Python CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

concurrency:
  group: \${{ github.workflow }}-\${{ github.ref }}
  cancel-in-progress: true

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install ruff
      - run: ruff check .
      - run: ruff format --check .

  test:
    needs: lint
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ['3.10', '3.11', '3.12']
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: \${{ matrix.python-version }}
      - run: pip install -e ".[dev]"
      - run: pytest --cov=src --cov-report=xml
      - uses: codecov/codecov-action@v4
        if: always()

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install semgrep
      - run: semgrep ci --config p/default
`,

    fullstack: `name: Full Stack CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

concurrency:
  group: \${{ github.workflow }}-\${{ github.ref }}
  cancel-in-progress: true

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
      - run: npm ci
      - run: npx biome ci .

  test-backend:
    needs: lint
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
      - run: npm ci
      - run: npm test -- --coverage
      - uses: codecov/codecov-action@v4

  test-frontend:
    needs: lint
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
      - run: npm ci
      - run: npx playwright install --with-deps
      - run: npx playwright test

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: semgrep/semgrep-action@v1
        with:
          config: p/default
      - uses: trufflesecurity/trufflehog@main
        with:
          extra_args: --only-verified
`,
};

/**
 * Detect project type
 */
async function detectProjectType() {
    const fsSync = require('fs');

    if (fsSync.existsSync('pyproject.toml') || fsSync.existsSync('setup.py')) {
        return 'python';
    }

    if (fsSync.existsSync('package.json')) {
        const pkg = JSON.parse(fsSync.readFileSync('package.json', 'utf8'));
        const deps = { ...pkg.dependencies, ...pkg.devDependencies };

        // Check for frontend frameworks
        if (deps.react || deps.vue || deps.next || deps.nuxt || deps['@playwright/test']) {
            return 'fullstack';
        }

        return 'node';
    }

    return 'node';
}

/**
 * Generate CI workflow
 */
async function generateAction(options) {
    const spinner = createSpinner('Generating CI workflow...');
    spinner.start();

    try {
        const projectType = options.template || (await detectProjectType());
        const workflow = WORKFLOWS[projectType];

        if (!workflow) {
            throw new Error(`Unknown template: ${projectType}`);
        }

        // Create .github/workflows directory
        const workflowDir = path.join(process.cwd(), '.github', 'workflows');
        await fs.mkdir(workflowDir, { recursive: true });

        // Write workflow file
        const workflowPath = path.join(workflowDir, 'ci.yml');
        await fs.writeFile(workflowPath, workflow);

        spinner.succeed(`Generated ${projectType} CI workflow`);

        console.log(chalk.green(`\nCreated: ${workflowPath}`));
        console.log('\nWorkflow includes:');
        console.log('  - Linting');
        console.log('  - Testing with coverage');
        console.log('  - Security scanning');
        console.log('\nCommit and push to activate.');
    } catch (error) {
        spinner.fail('CI generation failed');
        console.error(error.message);
        process.exit(1);
    }
}

/**
 * Validate CI workflow
 */
async function validateAction(options) {
    const spinner = createSpinner('Validating CI config...');
    spinner.start();

    try {
        const workflowPath = path.join(process.cwd(), '.github', 'workflows', 'ci.yml');

        const fsSync = require('fs');
        if (!fsSync.existsSync(workflowPath)) {
            spinner.fail('No CI workflow found. Run: devtoolkit ci init');
            return;
        }

        // Basic validation
        const content = fsSync.readFileSync(workflowPath, 'utf8');
        const issues = [];

        if (!content.includes('on:')) {
            issues.push('Missing trigger events');
        }
        if (!content.includes('jobs:')) {
            issues.push('Missing jobs definition');
        }
        if (!content.includes('actions/checkout')) {
            issues.push('Missing checkout action');
        }
        if (content.includes('@main') || content.includes('@master')) {
            issues.push('Warning: Using mutable branch references instead of SHAs');
        }

        if (issues.length > 0) {
            spinner.warn('CI validation issues found:');
            for (const issue of issues) {
                console.log(chalk.yellow(`  - ${issue}`));
            }
        } else {
            spinner.succeed('CI workflow is valid');
        }
    } catch (error) {
        spinner.fail('Validation failed');
        console.error(error.message);
        process.exit(1);
    }
}

module.exports = function (program) {
    const ci = program.command('ci').description('CI/CD workflow management');

    ci.command('init')
        .description('Generate CI workflow')
        .option('-t, --template <type>', 'Project type (node/python/fullstack)')
        .action(generateAction);

    ci.command('validate').description('Validate CI configuration').action(validateAction);
};
