import { Command } from '../lib/command.mjs';
import { exists, readJSONFile } from '../lib/functions.mjs';
import { join, resolve } from 'node:path';
import { writeFile } from 'node:fs/promises';
import { StaticFilesMigration } from './migrations/static-files-migration.mjs';

export class UpdateCommand extends Command {
  config;
  migrations = [];

  constructor(config) {
    super(config);
    this.config = config;
  }

  async update(args) {
    const destinationPath = resolve(process.cwd(), args.destination_path);
    const webFolderPath = args.web_path ? resolve(process.cwd(), args.web_path) : undefined;
    const oldIndexPath = join(destinationPath, 'index.conf.json');

    if (await exists(oldIndexPath)) {
      const oldIndexJSON = await readJSONFile(oldIndexPath);
      if (!oldIndexJSON) {
        console.log(`Error reading index.conf.json file in destination folder.`);
        process.exit(1);
      }
      const newIndexConfigJSON = await readJSONFile(join(process.cwd(), 'index.conf.json'));
      if (!newIndexConfigJSON) {
        console.log(`Error reading index.conf.json file in current folder.`);
        process.exit(1);
      }

      const migrationsUpToLatest = this.getMigrationsInBetween(
        oldIndexJSON.version
      );
      const migrationsInBetween = migrationsUpToLatest.filter(
        (a) => a.version !== newIndexConfigJSON.version
      );

      if (oldIndexJSON.version !== newIndexConfigJSON.version) {
        process.stdout.write(
          `-> Update tool from ${oldIndexJSON.version} to ${newIndexConfigJSON.version}`
        );
        if (migrationsInBetween.length > 0) {
          process.stdout.write(
            ` over ${migrationsInBetween.map((a) => a.version).join(', ')}`
          );
        }
        process.stdout.write('\n');

        for (const migration of migrationsUpToLatest) {
          console.log(`
--> Run migration ${migration.version} ...`);
          try {
            await migration.up(destinationPath, webFolderPath);
          } catch (e) {
            console.log(
              `--> Error running migration ${migration.version}: ${e}`
            );
            await migration.down(destinationPath, webFolderPath);
            console.log('--> Aborted migration.');
            process.exit(1);
          }
        }

        await this.updateStaticFiles(oldIndexJSON, newIndexConfigJSON, destinationPath, oldIndexPath, webFolderPath);
      } else {
        console.log(`Nothing to do.`);
        process.exit(0);
      }
    } else {
      console.log(
        `Missing index.conf.json destination_path does not exist: ${destinationPath}.`
      );
      process.exit(1);
    }
  }

  async updateStaticFiles(oldIndexConfJSON, newIndexConfJSON, destinationPath, oldIndexConfPath, webFolderPath) {
    const staticFilesMigration = new StaticFilesMigration();

    try {
      console.log(`
--> Run static files migration ...`);
      await staticFilesMigration.up(destinationPath, webFolderPath);

      // make sure the version is the same as the new one
      oldIndexConfJSON = await readJSONFile(oldIndexConfPath);
      oldIndexConfJSON.version = newIndexConfJSON.version;
      await writeFile(oldIndexConfPath, JSON.stringify(oldIndexConfJSON, null, 2));
    } catch (e) {
      console.log(`--> Error running static files migration: ${e}`);
      await staticFilesMigration.down(destinationPath, webFolderPath);
      console.log('--> Aborted migration.');
      process.exit(1);
    }
  }

  getMigrationsInBetween(currentVersion) {
    const migrationOfCurrentVersionIndex = this.migrations.findIndex(
      (a) => a.version === currentVersion
    );
    if (migrationOfCurrentVersionIndex > -1) {
      return this.migrations.slice(migrationOfCurrentVersionIndex + 1);
    } else {
      return this.migrations;
    }
  }
}
