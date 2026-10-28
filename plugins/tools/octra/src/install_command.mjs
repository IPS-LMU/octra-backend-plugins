import chalk from 'chalk';
import { cp, rename, rm, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { exists, readJSONFile, Command } from '../lib/index.mjs';

export class InstallCommand extends Command {
  constructor(globalConfig) {
    super(globalConfig);
  }

  async install(args) {
    const webFolderPath = args.web_path ? resolve(process.cwd(), args.web_path) : undefined;
    const appToken = process.env.OCB_APP_TOKEN;
    const apiURL = args.api_url;

    try {
      if (webFolderPath) {
        if (!(await exists(webFolderPath))) {
          throw new Error(`web_path does not exist: ${webFolderPath}. Abort.`);
        }

        await this.installWebApplication(webFolderPath, appToken, apiURL);
        await this.installManual(webFolderPath);

        this.logger.verbose('-> Cleanup...');
        await rm(join(process.cwd(), 'web'), { recursive: true });
        await rm(join(process.cwd(), 'manual'), { recursive: true });
      }
    } catch (e) {
      this.logger.error(e?.message);
      process.exit(1);
    }
    this.logger.success('Successfully installed.');
  }

  async installWebApplication(webFolderPath, appToken, apiURL) {
    if (await exists(join(webFolderPath, 'apps', 'octra'))) {
      throw new Error(`Octra web application already exists in web folder: ${webFolderPath}. Abort.`);
    }

    if (!appToken) {
      throw new Error(`Octra web application needs an app token. Abort.`);
    }

    if (!apiURL) {
      throw new Error(`Octra web application needs an api_url. Abort.`);
    }

    if (!(await exists('web', join(webFolderPath, 'apps', 'octra')))) {
      throw new Error(`Can't find web folder in new tool package. Abort.`);
    }

    this.logger.verbose('Install web-application...');
    this.logger.verbose(`-> Copy files to web apps folder...`);
    await cp('web', join(webFolderPath, 'apps', 'octra'), { recursive: true });
    this.logger.verbose(`-> Create appconfig.json...`);
    const newAppConfigPath = join(webFolderPath, 'apps', 'octra', 'config', 'appconfig.json');
    await rename(join(webFolderPath, 'apps', 'octra', 'config', 'appconfig_sample.json'), newAppConfigPath);
    const appConfig = await readJSONFile(newAppConfigPath);
    appConfig.api = {
      url: apiURL,
      appToken,
    };
    appConfig.octra.supportEmail = process.env.OCB_SUPPORT_FEEDBACK_EMAIL || process.env.OCB_SUPPORT_ADMIN_EMAIL || 'no-email-provided@example.com';
    await writeFile(newAppConfigPath, JSON.stringify(appConfig, null, 2), { encoding: 'utf8' });
    this.logger.verbose(`-> Change appconfig.json...`);
  }

  async installManual(webFolderPath) {
    const newManualFolderPath = join(process.cwd(), 'manual');

    this.logger.verbose(`-> Copy manual folder...`);
    if (!(await exists(newManualFolderPath))) {
      throw new Error(`Missing manual. Abort.`);
    }

    if (await exists(join(webFolderPath, 'manuals', 'octra'))) {
      await rm(join(webFolderPath, 'manuals', 'octra'), { recursive: true });
    }

    await cp(newManualFolderPath, join(webFolderPath, 'manuals', 'octra'), { recursive: true });
    this.logger.verbose(chalk.green(`-> Installed octra manual successfully.`));
  }
}
