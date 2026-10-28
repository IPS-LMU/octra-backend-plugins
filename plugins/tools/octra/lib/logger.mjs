import chalk from 'chalk';

export class LoggerOptions {
  format = 'shell'; // "json" | "shell"
  verbose = false;

  constructor(partial) {
    Object.assign(this, partial);
  }
}

export class Logger {
  options;

  constructor(options = new LoggerOptions()) {
    this.options = options;
  }

  log(message) {
    if (this.options.format === 'shell') {
      console.log(message);
    } else if (this.options.format === 'json') {
      console.log(
        JSON.stringify({
          type: 'info',
          message,
          timestamp: Date.now(),
        }),
      );
    }
  }

  warn(message) {
    if (this.options.format === 'shell') {
      console.log(chalk.rgb(255, 165, 0)(message));
    } else if (this.options.format === 'json') {
      console.log(
        JSON.stringify({
          type: 'warning',
          message,
          timestamp: Date.now(),
        }),
      );
    }
  }

  error(message) {
    if (this.options.format === 'shell') {
      process.stderr.write(chalk.red(message) + '\n');
    } else if (this.options.format === 'json') {
      process.stderr.write(
        JSON.stringify({
          type: 'error',
          message,
          timestamp: Date.now(),
        }) + '\n',
      );
    }
  }

  verbose(message) {
    if (this.options.verbose) {
      if (this.options.format === 'shell') {
        console.log(message);
      } else if (this.options.format === 'json') {
        console.log(
          JSON.stringify({
            type: 'info',
            message,
            timestamp: Date.now(),
          }),
        );
      }
    }
  }

  success(message) {
    if (this.options.verbose) {
      if (this.options.format === 'shell') {
        console.log(chalk.green(message));
      } else if (this.options.format === 'json') {
        console.log(
          JSON.stringify({
            type: 'success',
            message,
            timestamp: Date.now(),
          }),
        );
      }
    }
  }
}
