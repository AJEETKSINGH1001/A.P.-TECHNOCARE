from config.logging_config import setup_logging
from database.migrations import migrate
from database.seed import seed
from ui.app_window import run_app

def main():
    setup_logging(); migrate(); seed(); run_app()
if __name__=="__main__": main()
