import os
import re

class SCPInterpreter:
    def __init__(self):
        # Stores variables grouped by type: ability, gear, contained
        self.memory = {
            "ability": {},
            "gear": {},
            "contained": {}
        }

    def is_quoted(self, raw):
        return (
            len(raw) >= 2 and
            ((raw.startswith("'") and raw.endswith("'")) or
             (raw.startswith('"') and raw.endswith('"')) or
             (raw.startswith("`") and raw.endswith("`")))
        )

    def parse_value(self, raw):
        raw = raw.strip()
        # Handle 'string', "string", or `string`
        if self.is_quoted(raw):
            return raw[1:-1]
        # Handle integers and floats
        if re.match(r'^-?\d+$', raw):
            return int(raw)
        if re.match(r'^-?\d+\.\d+$', raw):
            return float(raw)
        raise SyntaxError(f"Invalid value '{raw}'. Expected 'string', \"string\", `string`, or number.")

    def resolve_output_arg(self, arg, filename, line_num):
        arg = arg.strip()
        # If it's a quoted string ('...', "...", `...`), return the text inside
        if self.is_quoted(arg):
            return arg[1:-1]
        # Otherwise, check if it's a defined variable name
        for kw in ("ability", "gear", "contained"):
            if arg in self.memory[kw]:
                return self.memory[kw][arg]
        raise NameError(f"Line {line_num} in {filename}: '{arg}' is not a quoted string or defined variable.")

    def run_file(self, filename):
        if not os.path.exists(filename):
            print(f"[ERROR] File not found: {filename}")
            return

        ext = os.path.splitext(filename)[1].lower()

        # Rules per file extension: (required_variable_keyword, required_log_command)
        file_rules = {
            ".scp": ("ability", "voiceline"),
            ".mtf": ("gear", "comms"),
            ".site": ("contained", "paalert")
        }

        if ext not in file_rules:
            print(f"[ERROR] Unsupported file extension: {ext}")
            return

        expected_var_kw, expected_log_cmd = file_rules[ext]
        print(f"--- Running {filename} ({ext}) ---")

        with open(filename, "r", encoding="utf-8") as f:
            for line_num, raw_line in enumerate(f, start=1):
                line = raw_line.strip()
                if not line or line.startswith("#") or line.startswith("//"):
                    continue

                # Require semicolon at the end
                if not line.endswith(";"):
                    print(f"[SYNTAX ERROR] Line {line_num} in {filename}: Missing ';' at end of statement.")
                    continue

                stmt = line[:-1].strip()

                # 1. Check for console output calls: voiceline(...), comms(...), paalert(...)
                log_match = re.match(r'^(voiceline|comms|paalert)\s*\((.*)\)$', stmt)
                if log_match:
                    cmd, inner_arg = log_match.groups()
                    if cmd != expected_log_cmd:
                        print(f"[TYPE ERROR] Line {line_num} in {filename}: '{cmd}()' is not allowed in {ext} files. Use '{expected_log_cmd}()' instead.")
                        continue
                    try:
                        output_val = self.resolve_output_arg(inner_arg, filename, line_num)
                        print(f"[{cmd.upper()}] {output_val}")
                    except NameError as e:
                        print(f"[RUNTIME ERROR] {e}")
                    continue

                # 2. Check for variable assignments: keyword varName = value
                var_match = re.match(r'^([a-zA-Z_]+)\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(.+)$', stmt)
                if var_match:
                    kw, var_name, raw_val = var_match.groups()
                    if kw != expected_var_kw:
                        print(f"[TYPE ERROR] Line {line_num} in {filename}: '{kw}' is not allowed in {ext} files. Use '{expected_var_kw} {var_name} = ...;' instead.")
                        continue
                    try:
                        val = self.parse_value(raw_val)
                        self.memory[kw][var_name] = val
                    except SyntaxError as e:
                        print(f"[SYNTAX ERROR] Line {line_num} in {filename}: {e}")
                    continue

                print(f"[SYNTAX ERROR] Line {line_num} in {filename}: Unrecognized syntax '{line}'")

if __name__ == "__main__":
    engine = SCPInterpreter()
    for file in ["test.scp", "scp.mtf", "main.site"]:
        if os.path.exists(file):
            engine.run_file(file)
