import { execSync, spawn } from 'child_process';
import { existsSync, writeFileSync, readFileSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';
import chalk from 'chalk';
import ora from 'ora';
import { logger } from '../utils/logger.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
// Resolve the sync script path relative to the CLI's assets
const ASSETS_DIR = join(__dirname, '..', 'assets');
const SYNC_SCRIPT = join(ASSETS_DIR, 'scripts', 'google_drive_sync.py');

export interface DriveOptions {
  force?: boolean;
  files?: string[];
}

function getPython(): string {
  for (const cmd of ['python3', 'python']) {
    try {
      execSync(`${cmd} --version`, { stdio: 'ignore' });
      return cmd;
    } catch {
      // try next
    }
  }
  throw new Error('Python 3 is required but not found. Install it from https://python.org');
}

function runSyncScript(args: string[], options: { cwd?: string } = {}): Promise<void> {
  return new Promise((resolve, reject) => {
    const python = getPython();

    if (!existsSync(SYNC_SCRIPT)) {
      reject(new Error(`Sync script not found: ${SYNC_SCRIPT}\nTry running 'uipro init' first.`));
      return;
    }

    const child = spawn(python, [SYNC_SCRIPT, ...args], {
      stdio: 'inherit',
      cwd: options.cwd,
    });

    child.on('close', (code) => {
      if (code === 0) {
        resolve();
      } else {
        reject(new Error(`Sync script exited with code ${code}`));
      }
    });

    child.on('error', reject);
  });
}

export async function driveAuthCommand(): Promise<void> {
  logger.title('Google Drive Setup');
  console.log(chalk.dim('Connect your Google Drive to sync design data CSV files.\n'));

  try {
    await runSyncScript(['auth']);
  } catch (error) {
    if (error instanceof Error) {
      logger.error(error.message);
    }
    process.exit(1);
  }
}

export async function driveStatusCommand(): Promise<void> {
  try {
    await runSyncScript(['status']);
  } catch (error) {
    if (error instanceof Error) {
      logger.error(error.message);
    }
    process.exit(1);
  }
}

export async function driveListCommand(): Promise<void> {
  const spinner = ora('Connecting to Google Drive...').start();
  try {
    spinner.stop();
    await runSyncScript(['list']);
  } catch (error) {
    spinner.fail('Failed to list Drive files');
    if (error instanceof Error) {
      logger.error(error.message);
    }
    process.exit(1);
  }
}

export async function drivePullCommand(options: DriveOptions): Promise<void> {
  logger.title('Google Drive Pull');

  const spinner = ora('Downloading CSV files from Google Drive...').start();
  try {
    spinner.stop();
    const args = ['pull'];
    if (options.force) args.push('--force');
    await runSyncScript(args);
  } catch (error) {
    spinner.fail('Pull failed');
    if (error instanceof Error) {
      logger.error(error.message);
    }
    process.exit(1);
  }
}

export async function drivePushCommand(options: DriveOptions): Promise<void> {
  logger.title('Google Drive Push');

  const spinner = ora('Uploading CSV files to Google Drive...').start();
  try {
    spinner.stop();
    const args = ['push', ...(options.files ?? [])];
    await runSyncScript(args);
  } catch (error) {
    spinner.fail('Push failed');
    if (error instanceof Error) {
      logger.error(error.message);
    }
    process.exit(1);
  }
}
