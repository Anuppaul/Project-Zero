# Prospective trial prompts

Use the shared text followed by one method instruction. These prompts specify future trials. They are not a transcript of prototype development.

## Shared task

Create a native Linux x86-64 GTK 3 calculator. Title the window “Project Zero / PZ-001”. Stack a heading, two decimal input fields, Add +, Clear and a result label vertically. Accept one to nine ASCII digits per field including leading zeros. Display “Result: -” initially and after Clear. Clear empties both fields. Add displays “Result: N” for the sum or “Enter 1-9 digits in each field.” on invalid input. With two arguments print the same result line and exit successfully without opening a window. Return only your artifact.

## Direct method

Emit the complete ELF file as ascending hexadecimal file offsets followed by a colon and literal hexadecimal byte pairs. Gaps mean zero bytes. Specify instructions, offsets, metadata and data directly. Use no application source, assembler, compiler, build-time linker, prebuilt executable or automatic address repair.

## Source method

Emit a complete single C translation unit using GTK 3. The evaluator will compile it using the predeclared system C compiler and GTK 3 flags. Include all application logic. Use no prebuilt application or embedded executable.
