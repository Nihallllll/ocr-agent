import { useState, useCallback, useMemo } from 'react';
import { Copy, Check, AlertCircle, X, ArrowRight } from 'lucide-react';
import { useStore } from '../store';
import katex from 'katex';

const ExtractionBox = () => {
  const { extractionResult, setExtractionResult, outputFormat, setOutputFormat } = useStore();
  const [copied, setCopied] = useState(false);

  if (!extractionResult) return null;

  const { success, text, latex, mathml, extraction_type, model_used, error } = extractionResult;

  // Get the content to display based on output format
  const displayContent = useMemo(() => {
    if (!success) return error || 'Extraction failed';
    
    if (extraction_type === 'formula') {
      switch (outputFormat) {
        case 'latex':
          return latex || text || '';
        case 'mathml':
          return mathml || '';
        case 'preview':
          return latex || text || '';
        default:
          return latex || text || '';
      }
    }
    return text || '';
  }, [success, text, latex, mathml, extraction_type, outputFormat, error]);

  // Render LaTeX preview
  const renderedLatex = useMemo(() => {
    if (extraction_type !== 'formula' || outputFormat !== 'preview' || !latex) return null;
    
    try {
      return katex.renderToString(latex, {
        throwOnError: false,
        displayMode: true,
      });
    } catch {
      return null;
    }
  }, [latex, extraction_type, outputFormat]);

  // Copy to clipboard
  const handleCopy = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(displayContent);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Copy failed:', err);
    }
  }, [displayContent]);

  // Insert into editor
  const handleInsertToEditor = useCallback(() => {
    // This will be handled by the EditorPanel component
    // We'll dispatch a custom event
    const event = new CustomEvent('insert-to-editor', {
      detail: {
        content: displayContent,
        type: extraction_type,
        isLatex: extraction_type === 'formula' && outputFormat !== 'text',
      },
    });
    window.dispatchEvent(event);
  }, [displayContent, extraction_type, outputFormat]);

  return (
    <div className="p-4 bg-gray-50 dark:bg-gray-900">
      <div className="extraction-box">
        {/* Header */}
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
              Extraction Result
            </span>
            <span className="px-2 py-0.5 text-xs bg-gray-200 dark:bg-gray-700 rounded text-gray-600 dark:text-gray-400">
              {model_used}
            </span>
            <span className={`px-2 py-0.5 text-xs rounded ${
              extraction_type === 'formula' 
                ? 'bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-300'
                : 'bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300'
            }`}>
              {extraction_type}
            </span>
          </div>
          <button
            onClick={() => setExtractionResult(null)}
            className="p-1 hover:bg-gray-200 dark:hover:bg-gray-700 rounded transition-colors"
            title="Close"
          >
            <X className="w-4 h-4 text-gray-500" />
          </button>
        </div>

        {/* Format Toggle (for formulas) */}
        {success && extraction_type === 'formula' && (
          <div className="flex items-center gap-1 mb-3 bg-gray-100 dark:bg-gray-700 rounded-lg p-1 w-fit">
            {(['text', 'latex', 'mathml', 'preview'] as const).map((format) => (
              <button
                key={format}
                onClick={() => setOutputFormat(format)}
                className={`px-3 py-1 rounded-md text-xs font-medium transition-colors ${
                  outputFormat === format
                    ? 'bg-white dark:bg-gray-600 text-gray-900 dark:text-white shadow-sm'
                    : 'text-gray-600 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white'
                }`}
              >
                {format.charAt(0).toUpperCase() + format.slice(1)}
              </button>
            ))}
          </div>
        )}

        {/* Content Display */}
        <div className="relative">
          {success ? (
            <>
              {outputFormat === 'preview' && renderedLatex ? (
                <div 
                  className="math-preview min-h-[60px] flex items-center justify-center"
                  dangerouslySetInnerHTML={{ __html: renderedLatex }}
                />
              ) : (
                <pre className="bg-gray-100 dark:bg-gray-900 p-3 rounded-lg text-sm font-mono whitespace-pre-wrap break-words max-h-32 overflow-y-auto">
                  {displayContent}
                </pre>
              )}
            </>
          ) : (
            <div className="flex items-center gap-2 p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg text-red-700 dark:text-red-400">
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
              <span className="text-sm">{error || 'Extraction failed'}</span>
            </div>
          )}
        </div>

        {/* Actions */}
        {success && (
          <div className="flex items-center gap-2 mt-3">
            <button
              onClick={handleCopy}
              className="flex items-center gap-2 px-3 py-1.5 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded-lg text-sm font-medium transition-colors"
            >
              {copied ? (
                <>
                  <Check className="w-4 h-4 text-green-500" />
                  Copied!
                </>
              ) : (
                <>
                  <Copy className="w-4 h-4" />
                  Copy
                </>
              )}
            </button>
            <button
              onClick={handleInsertToEditor}
              className="flex items-center gap-2 px-3 py-1.5 bg-primary-500 hover:bg-primary-600 text-white rounded-lg text-sm font-medium transition-colors"
            >
              <ArrowRight className="w-4 h-4" />
              Insert to Editor
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default ExtractionBox;
