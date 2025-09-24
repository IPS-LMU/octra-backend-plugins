import { Command } from '../lib/command.mjs';
import { resolve, join } from 'node:path';
import { cp, rm } from 'node:fs/promises';
import {exists } from "../lib/functions.mjs";
import chalk from 'chalk';

export class InstallCommand extends Command {
  config;

  constructor(config) {
    super(config);
    this.config = config;
  }

  async install(args) {
    const webFolderPath = args.web_path ? resolve(process.cwd(), args.web_path) : undefined;
    const appToken = args.app_token;
    const apiURL = args.api_url;

    try {
      if (webFolderPath) {
        if (!(await exists(webFolderPath))) {
          throw new Error(`web_path does not exist: ${webFolderPath}. Abort.`);
        }

        await this.installWebApplication(webFolderPath, appToken, apiURL);
        await this.installManual(webFolderPath);

        console.log("-> Cleanup...");
        await rm(join(process.cwd(), "web"), { recursive: true});
        await rm(join(process.cwd(), "manual"), {recursive: true});
      }
    } catch (e) {
      console.log(chalk.red(e.message));
      process.exit(1);
    }
    console.log(chalk.green("Successfully installed."));
  }

  async installWebApplication(webFolderPath, appToken, apiURL){
    if (await exists(join(webFolderPath, "apps", "emu-webapp"))) {
      throw new Error(`Emu-webApp web application already exists in web folder: ${webFolderPath}. Abort.`);
    }

    if (!(await exists("web", join(webFolderPath, "apps", "emu-webapp")))) {
      throw new Error(`Can't find web folder in new tool package. Abort.`);
    }

    console.log("Install web-application...");
    console.log(`-> Copy files to web apps folder...`);
    await cp("web", join(webFolderPath, "apps", "emu-webapp"), { recursive: true });
  }

  async installManual(webFolderPath){
    const newManualFolderPath = join(process.cwd(), "manual");

    console.log(`-> Copy manual folder...`);
    if (!(await exists(newManualFolderPath))) {
      throw new Error(`Missing manual. Abort.`);
    }

    if (await exists(join(webFolderPath, "manuals", "emu-webapp"))) {
      await rm(join(webFolderPath, "manuals", "emu-webapp"), { recursive: true });
    }

    await cp(newManualFolderPath, join(webFolderPath, "manuals", "emu-webapp"), {recursive: true });
    console.log(chalk.green(`-> Installed emu-webapp manual successfully.`));
  }
}
