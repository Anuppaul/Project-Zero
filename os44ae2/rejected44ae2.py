from picked44ae2 import run,Path,sys
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]),reject=True)
