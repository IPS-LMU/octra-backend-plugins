import { ChildProcess, exec } from 'child_process';
import process from 'node:process';

export class ScriptRunnerOptions {
  showOutput = false;
  env = {};
  redirectStdin = false;
  catchOutput = (data) => {};
  catchError = (data) => {};

  constructor(partial) {
    Object.assign(this, {
      ...(partial ?? {}),
    });
  }
}

export class ScriptRunner {
  static async run(
    scriptPath,
    options = new ScriptRunnerOptions(),
    processCreatedCallback = (process) => {}
  ) {
    return new Promise((resolve, reject) => {
      options = new ScriptRunnerOptions(options);
      let output = '';
      let error = '';

      const childProcess = exec(scriptPath, {
        env: { ...process.env, ...options.env },
      });

      let pipeLine;
      if (childProcess) {
        processCreatedCallback(childProcess);
        // redirect inputs from parent to child
        if (options.redirectStdin) {
          process.stdin.pipe(childProcess.stdin).on('error', (err) => {
            process.stdout.write(err.message);
          });
        }
        childProcess.stdin.on('data', (data) => {}); // hack to allow inputs to child

        childProcess.stdout.on('data', (data) => {
          output += data;
          if (options.showOutput) {
            process.stdout.write(data);
          }
          options.catchOutput(data);
        });
        childProcess.stdout.on('error', (data) => {
          error += data;

          if (options.showOutput) {
            process.stdout.write(data.message ?? data.toString());
          }
          options.catchError(data.message);
        });

        childProcess.stderr.on('data', (data) => {
          error += data;

          if (options.showOutput) {
            process.stdout.write(data);
          }
          options.catchError(data);
        });

        // what to do when the command is done
        childProcess.on('close', (code) => {
          if (pipeLine) {
            pipeLine.destroy();
          }
          if (code !== null && code !== 0 && error !== '') {
            reject(error);
          } else {
            resolve(output);
          }
        });
        // redirect inputs from parent to child
        if (options.redirectStdin) {
          process.stdin.pipe(childProcess.stdin).on('error', (err) => {
            process.stdout.write(err?.message);
          });
        }
        childProcess.stdin.on('data', (data) => {}); // hack to allow inputs to child
      } else {
        if (pipeLine) {
          pipeLine.destroy();
        }
        reject("Can't run script.");
      }
    });
  }
}
