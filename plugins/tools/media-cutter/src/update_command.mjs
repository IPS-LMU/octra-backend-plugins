import { writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { Command, exists, readJSONFile } from '../lib/index.mjs';
import { StaticFilesMigration } from './migrations/static-files-migration.mjs';

export class UpdateCommand extends Command {
  migrations = [];

  constructor(globalConfig) {
    super(globalConfig);
  }

  async update(args) {
    const destinationPath = resolve(process.cwd(), args.destination_path);
    const webFolderPath = args.web_path ? resolve(process.cwd(), args.web_path) : undefined;
    const oldIndexPath = join(destinationPath, 'index.conf.json');

    if (await exists(oldIndexPath)) {
      const oldIndexJSON = await readJSONFile(oldIndexPath);
      if (!oldIndexJSON) {
        this.logger.error(`Error reading index.conf.json file in destination folder.`);
        process.exit(1);
      }
      const newIndexConfigJSON = await readJSONFile(join(process.cwd(), 'index.conf.json'));
      if (!newIndexConfigJSON) {
        this.logger.error(`Error reading index.conf.json file in current folder.`);
        process.exit(1);
      }

      const migrationsUpToLatest = this.getMigrationsInBetween(oldIndexJSON.version);
      const migrationsInBetween = migrationsUpToLatest.filter((a) => a.version !== newIndexConfigJSON.version);

      if (oldIndexJSON.version !== newIndexConfigJSON.version) {
        process.stdout.write(`-> Update tool from ${oldIndexJSON.version} to ${newIndexConfigJSON.version}`);
        if (migrationsInBetween.length > 0) {
          process.stdout.write(` over ${migrationsInBetween.map((a) => a.version).join(', ')}`);
        }
        process.stdout.write('\n');

        for (const migration of migrationsUpToLatest) {
          this.logger.verbose(`
--> Run migration ${migration.version} ...`);
          try {
            await migration.up(destinationPath, webFolderPath);
          } catch (e) {
            this.logger.error(`--> Error running migration ${migration.version}: ${e}`);
            await migration.down(destinationPath, webFolderPath);
            this.logger.error('--> Aborted migration.');
            process.exit(1);
          }
        }

        await this.updateStaticFiles(oldIndexJSON, newIndexConfigJSON, destinationPath, oldIndexPath, webFolderPath);
      } else {
        this.logger.verbose(`Nothing to do.`);
        process.exit(0);
      }
    } else {
      this.logger.error(`Missing index.conf.json destination_path does not exist: ${destinationPath}.`);
      process.exit(1);
    }
  }

  async updateStaticFiles(oldIndexConfJSON, newIndexConfJSON, destinationPath, oldIndexConfPath, webFolderPath) {
    const staticFilesMigration = new StaticFilesMigration(this.globalConfig);

    try {
      this.logger.verbose(`
--> Run static files migration ...`);
      await staticFilesMigration.up(destinationPath, webFolderPath);

      // make sure the version is the same as the new one
      oldIndexConfJSON = await readJSONFile(oldIndexConfPath);
      oldIndexConfJSON.version = newIndexConfJSON.version;
      await writeFile(oldIndexConfPath, JSON.stringify(oldIndexConfJSON, null, 2));
    } catch (e) {
      this.logger.error(`--> Error running static files migration: ${e}`);
      await staticFilesMigration.down(destinationPath, webFolderPath);
      this.logger.error('--> Aborted migration.');
      process.exit(1);
    }
  }

  getMigrationsInBetween(currentVersion) {
    const migrationOfCurrentVersionIndex = this.migrations.findIndex((a) => a.version === currentVersion);
    if (migrationOfCurrentVersionIndex > -1) {
      return this.migrations.slice(migrationOfCurrentVersionIndex + 1);
    } else {
      return this.migrations;
    }
  }
}
