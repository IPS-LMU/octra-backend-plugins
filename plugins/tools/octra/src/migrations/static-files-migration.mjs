import { cp, rm, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { Migration, readJSONFile, writeJSONFile } from '../../lib/index.mjs';

export class StaticFilesMigration extends Migration {
  version = 'last'; // this migration does not update
  globalConfig;

  constructor(globalConfig) {
    super(globalConfig);
  }

  async up(destinationFolder, webFolder) {
    let newIndexConfig = await readJSONFile(join(process.cwd(), 'index.conf.json'));
    const oldIndexConfig = await readJSONFile(join(destinationFolder, 'index.conf.json'));

    if (!newIndexConfig) {
      throw new Error(`Missing index.conf.json: ${join(process.cwd(), 'index.conf.json')}`);
    }

    this.logger.verbose('-> Replace Octra Web App...');
    await this.replaceWebApplication(webFolder);
    this.logger.verbose('-> Replace Octra Manual...');
    await this.replaceManual(webFolder);

    // apply custom properties from old index.conf.json to new one
    newIndexConfig = {
      ...newIndexConfig,
      url: oldIndexConfig.url || '/',
      pid: oldIndexConfig.pid ?? '',
    };
    await writeJSONFile(join(process.cwd(), 'index.conf.json'), newIndexConfig);

    // remove old tool folder
    this.logger.verbose(`remove folder ${destinationFolder}`);
    await rm(destinationFolder, { recursive: true, force: true });
    await rm(join(process.cwd(), 'web'), { recursive: true, force: true });
    await rm(join(process.cwd(), 'manual'), { recursive: true, force: true });
    // copy new folder to old position
    this.logger.verbose(`copy folder ${process.cwd()} to ${destinationFolder}`);
    await cp(process.cwd(), destinationFolder, { recursive: true, force: true });
    // clean up on success
    await this.cleanUp();
  }

  async replaceWebApplication(webFolder) {
    const newWebPath = join(process.cwd(), 'web');
    const oldWebPath = join(webFolder, 'apps', 'octra');
    const oldWebAppConfigFolder = join(oldWebPath, 'config');
    const oldAppConfigPath = join(oldWebAppConfigFolder, 'appconfig.json');

    const newAppConfig = await readJSONFile(join(newWebPath, 'config', 'appconfig_sample.json'));
    const oldAppConfig = await readJSONFile(oldAppConfigPath);

    newAppConfig.octra.database = oldAppConfig.octra.database;
    newAppConfig.octra.login = oldAppConfig.octra.login;
    newAppConfig.octra.supportEmail =
      oldAppConfig.octra.supportEmail ||
      process.env.OCB_SUPPORT_FEEDBACK_EMAIL ||
      process.env.OCB_SUPPORT_ADMIN_EMAIL ||
      'no-email-provided@example.com';
    newAppConfig.api = {
      url: oldAppConfig.api.url,
      appToken: oldAppConfig.api.appToken,
    };

    await writeFile(join(newWebPath, 'config', 'appconfig.json'), JSON.stringify(newAppConfig, null, 2), 'utf8');

    // remove old web folder
    await rm(oldWebPath, { recursive: true, force: true });
    await cp(newWebPath, oldWebPath, { recursive: true, force: true });
  }

  async replaceManual(webFolder) {
    const newWebPath = join(process.cwd(), 'manual');
    const oldWebPath = join(webFolder, 'manuals', 'octra');

    // remove old manual folder
    await rm(oldWebPath, { recursive: true, force: true });
    await cp(newWebPath, oldWebPath, { recursive: true, force: true });
  }

  async down(destinationFolder, webFolder) {}
}
