import logging  # Python's built-in tool for app can record what it is doing while it runs.


def get_logger(name="application_service"):  # function that gives us a ready logger
    logger = logging.getLogger(name)  # create or get a logger with this name

    if not logger.handlers:  # only set up once, so messages don't print twice
        logger.setLevel(logging.INFO)  # show INFO, WARNING and ERROR messages

        handler = logging.StreamHandler()  # send the messages to the terminal
        formatter = logging.Formatter(  # decide how each log line looks in fromat
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"  # time,level,name,message
        )
        handler.setFormatter(formatter)  # attach the format to the handler
        logger.addHandler(handler)  # attach the handler to the logger

    return logger  # give the logger back to whoever called this function