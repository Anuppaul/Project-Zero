"""Apply the R34 enrolled firmware and signed-application checks to R35."""
from lab import profile
import q35
if __name__=='__main__':
    with profile():q35.run()
