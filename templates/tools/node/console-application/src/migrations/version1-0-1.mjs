import { Migration } from './migration.mjs';
import { cp } from 'node:fs/promises';
import { join } from 'node:path';

export class MigrationVersion101 extends Migration {
  version = '1.0.1';

  async up(destinationFolder) {
    const previousIndexConfigPath = join(destinationFolder, "index.conf.json");
    // 1. do backup of files affected by updates in this scope.
    // 2. Apply changes programmatically.
    // 3. Throw an error on fail. The changes are reverted by using the backup outside of this scope.
    await this.createTempDirectory();

    // backup index.conf.json path
    console.log(
      `copy from ${previousIndexConfigPath} to ${join(
        this.tempPath,
        'index.conf.json'
      )}`
    );
    await cp(previousIndexConfigPath, join(this.tempPath, 'index.conf.json'));
    await this.changeVersionToMigrationVersion(previousIndexConfigPath);

    // clean up on success
    await this.cleanUp();
  }

  async down(destinationFolder) {
    const previousIndexConfigPath = join(destinationFolder, "index.conf.json");
    console.log(`---> Revert changes for migration ${this.version}...`);
    await cp(join(this.tempPath, 'index.conf.json'), previousIndexConfigPath, {
      force: true,
    });

    // cleanup on failure after reverting back data
    await this.cleanUp();
  }
}
