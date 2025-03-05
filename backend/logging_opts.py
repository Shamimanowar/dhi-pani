import structlog

LOGGING_OPTS = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json_formatter": {
            "()": structlog.stdlib.ProcessorFormatter,
            "processor": structlog.processors.JSONRenderer(sort_keys=False),
        },
        "plain_console": {
            "class": "logging.Formatter",
            "format": "%(asctime)s %(levelname)s %(message)s",
        },
        "key_value": {
            "()": structlog.stdlib.ProcessorFormatter,
            "processor": structlog.processors.KeyValueRenderer(
                key_order=["timestamp", "level", "event", "logger"],
                sort_keys=False,
            ),
        },
    },
    "filters": {
        # "request_id": {
        #     "()": "log_request_id.filters.RequestIDFilter",
        # },
        "require_debug_false": {
            "()": "django.utils.log.RequireDebugFalse",
        },
        "require_debug_true": {
            "()": "django.utils.log.RequireDebugTrue",
        },
    },

    "handlers": {
        "null": {
            "class": "logging.NullHandler",
        },
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "plain_console",
            # "filters": ["request_id"],
        },
        "live_console": {
            "class": "logging.StreamHandler",
            "formatter": "plain_console",
            # "filters": ["require_debug_false", "request_id"],
            "filters": ["require_debug_false",],
        },
        "json_console": {
            "class": "logging.StreamHandler",
            "formatter": "json_formatter",
            # "filters": ["request_id"],
        },
        "debug_file": {
            "level": "DEBUG",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "logs/debug.log",
            "maxBytes": 10485760,
            "backupCount": 3,
            "formatter": "key_value",
            # "filters": ["request_id"],
        },
        "debug_json": {
            "level": "DEBUG",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "logs/debug_json.log",
            "maxBytes": 10485760,
            "backupCount": 3,
            "formatter": "json_formatter",
            # "filters": ["request_id"],
        },
    },
    "loggers": {
        "": {
            "handlers": ["console", "debug_file", "debug_json"],
            "propagate": True,
            "level": "INFO",
        },
        "django": {
            "handlers": ["console", "debug_file"],
            "propagate": True,
            "level": "INFO",
        },
        "backend": {
            "handlers": ["console", "debug_file"],
            "propagate": True,
            "level": "INFO",
        },
        "django.security.DisallowedHost": {
            "handlers": ["null"],
            "propagate": False,
        },
    },
}
