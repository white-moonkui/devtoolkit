#!/usr/bin/env node
'use strict';

const path = require('path');

// Add src to module path
process.env.NODE_PATH = path.join(__dirname, '..');
require('module').Module._initPaths();

// Run CLI
require('../src/cli').run();
