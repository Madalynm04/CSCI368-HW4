.PHONY: all clean
all: atm bank
atm:
	printf '#!/bin/sh\nexec python3 "$$(dirname "$$0")/atm.py" "$$@"\n' > atm
	chmod +x atm
bank:
	printf '#!/bin/sh\nexec python3 "$$(dirname "$$0")/bank.py" "$$@"\n' > bank
	chmod +x bank
clean:
	rm -f atm bank
