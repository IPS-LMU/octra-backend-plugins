import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import * as os from 'node:os';
import { join } from 'node:path';
import { exists, readJSONFile } from './functions.mjs';

/**
 * A migration should do the following:
 * 1. Backup data before doing changes in up();
 * 2. Apply changes in up(). Throw errors on failure.
 * 3. On failure down() is run by the caller if an error was thrown in up(). The down() method should revert all changes made in up()
 */
export class Migration {
  version;
  tempPath;
  globalConfig;
  logger;

  constructor(globalConfig) {
    this.globalConfig = globalConfig;
    this.logger = globalConfig.logger;
  }

  async up(destinationFolder, webFolder) {
    throw new Error('Not implemented');
  }

  async down(destinationFolder, webFolder) {
    throw new Error('Not implemented');
  }

  async createTempDirectory() {
    const cwd = process.cwd();
    const prefix = `example-tool-${this.version}-`;
    await process.chdir(os.tmpdir());
    const tempFolder = await mkdtemp(`ocb-tool-${prefix}`, {});
    await process.chdir(cwd);
    this.tempPath = join(os.tmpdir(), tempFolder);
    this.globalConfig.logger.verbose(`---> Created temp path in ${this.tempPath}...`);
  }

  async removeTempDirectory(path) {
    await rm(path, { recursive: true, force: true });
  }

  async cleanUp() {
    if (this.tempPath && this.tempPath !== '' && (await exists(this.tempPath))) {
      this.globalConfig.logger.verbose(`---> Remove temp folder ${this.tempPath} ...`);
      await this.removeTempDirectory(this.tempPath);
      this.globalConfig.logger.verbose(`---> Temp folder successfully removed.`);
    }
  }

  async changeVersionToMigrationVersion(previousIndexConfigPath) {
    // change version in index.conf.json
    const indexConfigJSON = await readJSONFile(previousIndexConfigPath);

    if (!indexConfigJSON) {
      throw new Error("Can't parse index.conf.json file.");
    }

    indexConfigJSON.version = this.version;
    await writeFile(previousIndexConfigPath, JSON.stringify(indexConfigJSON, null, 2));
  }
}
