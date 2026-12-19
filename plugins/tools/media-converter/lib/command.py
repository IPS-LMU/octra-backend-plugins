from lib.logger import Logger

class Command:
  CONFIG: any
  logger:Logger

  def __init__(self, config, args) -> None:
      self.CONFIG = config
      self.logger = Logger({
        "verbose": args.verbose,
        "format": "json"
      })
