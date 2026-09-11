using System.Runtime.CompilerServices;
using Autodesk.Revit.DB;

namespace DJPMCP.Plugin.Shared;

/// <summary>
///   Captures every non-blocking Revit warning into a list and deletes it
///   before the modal dialog surfaces. The command that owns the transaction
///   reads <see cref="Warnings"/> after commit and returns it in the JSON
///   response so the LLM/Python layer can auto-correct (e.g. dedup overlapping
///   walls) instead of needing the user to export an error HTML report.
///
///   Errors are passed through — they still surface through the normal
///   transaction failure path.
/// </summary>
public sealed class CapturingWarningsPreprocessor : IFailuresPreprocessor
{
    private readonly List<string> _warnings = new();
    public IReadOnlyList<string> Warnings => _warnings;

    public FailureProcessingResult PreprocessFailures(FailuresAccessor fa)
    {
        foreach (var f in fa.GetFailureMessages())
        {
            if (f.GetSeverity() == FailureSeverity.Warning)
            {
                _warnings.Add(f.GetDescriptionText());
                fa.DeleteWarning(f);
            }
        }
        return FailureProcessingResult.Continue;
    }
}

/// <summary>
///   Factory for pre-wired transactions with <see cref="CapturingWarningsPreprocessor"/>.
///   After commit, callers read the warnings back via <see cref="GetWarnings"/>.
///   A <see cref="ConditionalWeakTable{TKey,TValue}"/> is used so the association
///   is freed automatically when the transaction is disposed.
/// </summary>
public static class TxHelper
{
    private static readonly ConditionalWeakTable<Transaction, CapturingWarningsPreprocessor> _caps = new();

    public static Transaction Start(Document doc, string name)
    {
        var tx = new Transaction(doc, name);
        tx.Start();
        var cap = new CapturingWarningsPreprocessor();
        var opts = tx.GetFailureHandlingOptions();
        opts.SetFailuresPreprocessor(cap);
        opts.SetClearAfterRollback(true);
        tx.SetFailureHandlingOptions(opts);
        _caps.Add(tx, cap);
        return tx;
    }

    public static IReadOnlyList<string> GetWarnings(Transaction tx)
    {
        return _caps.TryGetValue(tx, out var cap)
            ? cap.Warnings
            : (IReadOnlyList<string>)Array.Empty<string>();
    }
}
