"""Lanceur de job : garde le run MLflow du job actif pendant tout le script.

Sur la plateforme managée, toutes les métriques d'un job vont dans UN run, même si le script
appelle mlflow.autolog() puis mlflow.log_metrics(). Ce lanceur reproduit ce comportement :
il ouvre le run créé par la plateforme, exécute le script de l'étudiant, puis ferme le run.
Fichier autonome (seul mlflow est importé) : il est aussi monté dans les conteneurs Docker.
"""
import os
import runpy
import sys
import traceback


def _executer(script):
    """Exécute le script ; en cas d'erreur, affiche la trace sans les lignes du lanceur."""
    try:
        runpy.run_path(script, run_name='__main__')
    except SystemExit:
        raise
    except BaseException as e:
        tb = e.__traceback__
        while tb is not None and ('runpy' in tb.tb_frame.f_code.co_filename
                                  or tb.tb_frame.f_code.co_filename == __file__):
            tb = tb.tb_next
        traceback.print_exception(type(e), e, tb)
        sys.exit(1)


def main():
    if len(sys.argv) < 2:
        print('usage : python lanceur.py script.py [arguments...]')
        sys.exit(2)
    script = sys.argv[1]
    sys.argv = sys.argv[1:]
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
    run_id = os.environ.pop('MLFLOW_RUN_ID', None)
    if not run_id:
        _executer(script)
        return
    import mlflow
    statut = 'FINISHED'
    mlflow.start_run(run_id=run_id)
    try:
        _executer(script)
    except SystemExit as e:
        if e.code not in (0, None):
            statut = 'FAILED'
            raise
    except BaseException:
        statut = 'FAILED'
        raise
    finally:
        while mlflow.active_run() is not None and mlflow.active_run().info.run_id != run_id:
            mlflow.end_run()
        mlflow.end_run(status=statut)


if __name__ == '__main__':
    main()
