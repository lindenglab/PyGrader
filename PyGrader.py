#!/usr/bin/env python3
import warnings
warnings.filterwarnings(
    "ignore",
    message=".*Pandas requires version .* of 'bottleneck'.*",
    category=UserWarning
)
import os
import readline
import glob
import pandas as pd

# —— Enable Tab‑completion of file paths in input() —————————
readline.set_completer_delims(' \t\n;')
def complete_path(text, state):
    matches = glob.glob(text + '*')
    return matches[state] if state < len(matches) else None
readline.set_completer(complete_path)
readline.parse_and_bind('tab: complete')

def collect_deductions(questions):
    """
    Interactive loop to collect deductions for a single student.
    Supports:
      - empty input → 0
      - 'back' → go back one question
      - 'quit' → cancel entry (raises KeyboardInterrupt)
    """
    n = len(questions)
    ded = [None] * n
    idx = 0
    print("\nEnter deductions (empty → 0; 'back' → revise previous; 'quit' → cancel):")
    while idx < n:
        q = questions[idx]
        resp = input(f"  {q}: ").strip().lower()
        if resp in ('quit', 'exit'):
            raise KeyboardInterrupt("User aborted entry.")
        if resp == 'back':
            if idx > 0:
                idx -= 1
            else:
                print("  Already at first question.")
            continue
        if resp == '':
            val = 0.0
        else:
            try:
                val = float(resp)
            except ValueError:
                print("  ✗ Invalid number; enter again.")
                continue
        ded[idx] = val
        idx += 1
    return ded

def main():
    infile  = input("Input student file (CSV/XLSX) [has 'Student ID' & 'Student' columns]: ").strip()
    outfile = input("Output CSV filename [deductions.csv]: ").strip() or "deductions.csv"
    sid_col, name_col = 'Student ID', 'Student'

    # Load students
    if infile.lower().endswith(('.xls', '.xlsx')):
        stu_df = pd.read_excel(infile, usecols=[sid_col, name_col], dtype={sid_col: str})
    else:
        stu_df = pd.read_csv(infile, usecols=[sid_col, name_col], dtype={sid_col: str})
    stu_df[sid_col] = stu_df[sid_col].str.strip()
    lookup = stu_df.drop_duplicates(subset=sid_col).set_index(sid_col)[name_col].to_dict()

    # Ensure output file exists and load graded IDs
    if not os.path.exists(outfile):
        pd.DataFrame(columns=[sid_col, name_col, 'Question', 'Deduction']).to_csv(outfile, index=False)
    graded_df = pd.read_csv(outfile, dtype={sid_col: str})
    graded_ids = set(graded_df[sid_col].unique())

    # Sections & questions
    n_sec = int(input("How many sections? ").strip())
    q_counts = [int(input(f"  Questions in Section {i+1}? ").strip()) for i in range(n_sec)]
    questions = [
        f"S{sec+1}_Q{q+1}"
        for sec, cnt in enumerate(q_counts)
        for q in range(cnt)
    ]

    print("\n→ Begin entering deductions.")
    print("   * Leave Student ID blank to finish.")
    print("   * On already-graded IDs: choose [s]kip or [r]e-grade.")
    print("   * Qs: empty→0, 'back'→prev, 'quit'→abort.")
    print("   * After entry: [y]=accept, [r]=redo all, [m]=modify one, [q]=abort.\n")

    try:
        while True:
            sid = input("Enter Student ID (blank to finish): ").strip()
            if not sid:
                break
            if sid not in lookup:
                print(f"  ✗ ID '{sid}' not found.")
                continue
            sname = lookup[sid]

            # re-grade check
            if sid in graded_ids:
                choice = input(f"{sname} ({sid}) already graded. [s]kip/[r]e-grade: ").strip().lower()
                if choice.startswith('s'):
                    continue
                if choice.startswith('r'):
                    full = pd.read_csv(outfile, dtype={sid_col: str})
                    full = full[full[sid_col] != sid]
                    full.to_csv(outfile, index=False)
                    graded_ids.remove(sid)
                    print(f"  ✓ Previous entries removed; re-grading.")
                else:
                    print("  Please type 's' or 'r'.")
                    continue

            if input(f"Confirm: {sname} ({sid})? [y/n]: ").strip().lower() not in ('y','yes'):
                continue

            # —— Collect once, then confirm/modify ——                
            ded_list = collect_deductions(questions)
            while True:
                print("\nYou entered:")
                for q, d in zip(questions, ded_list):
                    print(f"  {q}: {d}")
                action = input("Accept? [y=ok / r=redo all / m=modify one / q=abort]: ").strip().lower()
                if action == 'y':
                    break
                if action == 'r':
                    ded_list = collect_deductions(questions)
                    continue
                if action == 'm':
                    mod_q = input("Which question to modify? ").strip()
                    if mod_q in questions:
                        idx = questions.index(mod_q)
                        new = input(f"New value for {mod_q} (empty→0): ").strip()
                        try:
                            ded_list[idx] = float(new) if new else 0.0
                        except ValueError:
                            print("  Invalid number; no change.")
                        continue
                    else:
                        print("  Unrecognized question code.")
                        continue
                if action in ('q','quit','exit'):
                    raise KeyboardInterrupt()
                print("  Enter y, r, m, or q.")

            # Append to CSV
            df_out = pd.DataFrame([{
                sid_col: sid,
                name_col: sname,
                'Question': q,
                'Deduction': d
            } for q, d in zip(questions, ded_list)])
            df_out.to_csv(outfile, mode='a', header=False, index=False)
            graded_ids.add(sid)
            print("  ✓ Saved to file.\n")

    except KeyboardInterrupt:
        print("\nAborted. Partial results saved.")

    print(f"\nFinished! See '{outfile}'.\n")

if __name__ == "__main__":
    main()
