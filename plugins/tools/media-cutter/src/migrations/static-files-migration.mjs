import { glob } from 'glob';
import { cp, rm } from 'node:fs/promises';
import { join } from 'node:path';
import { exists, readJSONFile, writeJSONFile } from '../../lib/functions.mjs';
import { Migration } from '../../lib/migration.mjs';

export class StaticFilesMigration extends Migration {
  version = 'last'; // this migration does not update
  globalConfig;

  constructor(globalConfig) {
    super(globalConfig);
  }

  async up(destinationFolder, webFolder) {
    const previousIndexConfigPath = join(destinationFolder, 'index.conf.json');
    const previousIndexConfig = await readJSONFile(previousIndexConfigPath);
    let newIndexConfig = await readJSONFile(join(process.cwd(), 'index.conf.json'));

    if (!newIndexConfig) {
      throw new Error(`Missing index.conf.json: ${join(process.cwd(), 'index.conf.json')}`);
    }

    await this.replaceStaticFiles(destinationFolder);
    await this.replaceSourceFiles(destinationFolder, previousIndexConfig, newIndexConfig);

    // apply custom properties from old index.conf.json to new one
    newIndexConfig = {
      ...newIndexConfig,
      url: previousIndexConfig.url,
      pid: previousIndexConfig.pid,
    };
    await writeJSONFile(previousIndexConfigPath, newIndexConfig);

    // clean up on success
    await this.cleanUp();
  }

  async down(destinationFolder, webFolder) {}

  async replaceStaticFiles(destinationPath) {
    const filesToReplace = [
      '.gitignore',
      'io-validation.json',
      'index.conf.schema.json',
      'LICENSE.md',
      'package-lock.json',
      'package.json',
      'preferences.defaults.json',
      'preferences.schema.json',
      'README.md',
      'CHANGELOG.md',
    ];
    const cwd = process.cwd();

    for (const fileToReplace of filesToReplace) {
      const source = join(cwd, fileToReplace);
      const destination = join(destinationPath, fileToReplace);

      if (await exists(source)) {
        console.log(`---> replace ${source}
      -> ${destination}`);
        await rm(destination, { force: true, recursive: true });
        await cp(source, destination, { force: true, recursive: true });
      }
    }
  }

  async replaceSourceFiles(destinationFolder, previousIndexConfig, newIndexConfig) {
    // remove old source files first
    if (Object.keys(previousIndexConfig).includes('sourceFiles') && previousIndexConfig.sourceFiles.includes) {
      const files = await glob(previousIndexConfig.sourceFiles.includes, {
        ignore: previousIndexConfig.sourceFiles.excludes,
      });
      for (const file of files) {
        console.log(`---> Remove file: ${file}`);
        await rm(join(destinationFolder, file), { recursive: true, force: true });
      }
    }

    if (Object.keys(newIndexConfig).includes('sourceFiles') && newIndexConfig.sourceFiles.includes) {
      const files = await glob(newIndexConfig.sourceFiles.includes, {
        ignore: newIndexConfig.sourceFiles.excludes,
      });
      for (const file of files) {
        console.log(`---> Copy file: ${join(process.cwd(), file)} to ${join(destinationFolder, file)}`);
        await cp(join(process.cwd(), file), join(destinationFolder, file), {
          force: true,
          recursive: true,
        });
      }
    }
  }
}
