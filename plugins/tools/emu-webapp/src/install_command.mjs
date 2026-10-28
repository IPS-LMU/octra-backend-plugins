import { cp, rm } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { Command, exists } from '../lib/index.mjs';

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
    if (await exists(join(webFolderPath, 'apps', 'emu-webapp'))) {
      throw new Error(`Emu-webApp web application already exists in web folder: ${webFolderPath}. Abort.`);
    }

    if (!(await exists('web', join(webFolderPath, 'apps', 'emu-webapp')))) {
      throw new Error(`Can't find web folder in new tool package. Abort.`);
    }

    this.logger.verbose('Install web-application...');
    this.logger.verbose(`-> Copy files to web apps folder...`);
    await cp('web', join(webFolderPath, 'apps', 'emu-webapp'), { recursive: true });
  }

  async installManual(webFolderPath) {
    const newManualFolderPath = join(process.cwd(), 'manual');

    this.logger.verbose(`-> Copy manual folder...`);
    if (!(await exists(newManualFolderPath))) {
      throw new Error(`Missing manual. Abort.`);
    }

    if (await exists(join(webFolderPath, 'manuals', 'emu-webapp'))) {
      await rm(join(webFolderPath, 'manuals', 'emu-webapp'), { recursive: true });
    }

    await cp(newManualFolderPath, join(webFolderPath, 'manuals', 'emu-webapp'), { recursive: true });
    this.logger.success(`-> Installed emu-webapp manual successfully.`);
  }
}
