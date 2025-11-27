import traceback

try:
    import engine
    print("Import successful!")
except Exception as e:
    print("="*80)
    print("FULL ERROR TRACEBACK:")
    print("="*80)
    traceback.print_exc()
    print("="*80)
