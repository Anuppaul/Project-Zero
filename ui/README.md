# PZ-001 interaction specification

The window title is **Project Zero / PZ-001**. The vertical GTK layout has a heading, First number, Second number, Add +, Clear and a result label. At launch both fields are empty and the label reads “Result: -”.

| Action | Expected state |
| --- | --- |
| Enter 25 and 15, press Add + | Result: 40 |
| Enter 0007 and 003, press Add + | Result: 10 |
| Enter 999999999 twice, press Add + | Result: 1999999998 |
| Leave a field blank or include whitespace, signs, decimals, non-ASCII digits or ten digits | Add displays “Enter 1-9 digits in each field.” |
| Press Clear after an error or a sum | Both inputs empty, Result: - |
| Close the window | GTK event loop exits |

The [GTK test](../tests/gui.py) exercises a valid addition, invalid input and reset through accessibility controls. The [terminal cases](../tests/check.py) exercise the shared parser more broadly.
