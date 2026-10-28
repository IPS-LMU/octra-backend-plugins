export class Command {
  globalConfig;
  logger;

  constructor(globalConfig) {
    this.globalConfig = globalConfig;
    this.logger = globalConfig.logger;
  }
}
