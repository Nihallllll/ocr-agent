import { useState, useCallback, useMemo } from 'react';
import { Copy, Check, AlertCircle, X, ArrowRight, Edit2, RotateCcw, FileText } from 'lucide-react';
import { useStore } from '../store';
import katex from 'katex';
import WordExportDialog from './WordExportDialog';

const ExtractionBox = () => {
  const { extractionResult, setExtractionResult, outputFormat, setOutputFormat } = useStore();
  const [copied, setCopied] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [editedLatex, setEditedLatex] = useState('');
  const [showWordExport, setShowWordExport] = useState(false);

  if (!extractionResult) return null;

  const { success, text, latex, mathml, extraction_type, model_used, error } = extractionResult;
  
  // The actual LaTeX to use (edited or original)
  const currentLatex = isEditing ? editedLatex : (latex || text || '');

  // Get the content to display based on output format
  const displayContent = useMemo(() => {
    if (!success) return error || 'Extraction failed';
    
    if (extraction_type === 'formula') {
      switch (outputFormat) {
        case 'latex':
          return currentLatex;
        case 'mathml':
          return mathml || '';
        case 'preview':
          return currentLatex;
        default:
          return currentLatex;
      }
    }
    return text || '';
  }, [success, text, currentLatex, mathml, extraction_type, outputFormat, error]);

  // Render LaTeX preview
  const renderedLatex = useMemo(() => {
    if (extraction_type !== 'formula' || outputFormat !== 'preview' || !currentLatex) return null;
    
    try {
      console.log('[ExtractionBox] Rendering LaTeX:', currentLatex);
      const html = katex.renderToString(currentLatex, {
        throwOnError: false,
        displayMode: true,
        strict: false,
        trust: true,
      });
      console.log('[ExtractionBox] Rendered HTML:', html?.substring(0, 100));
      return html;
    } catch (err) {
      console.error('[ExtractionBox] KaTeX render error:', err);
      return `<span class="text-red-500">KaTeX Error: ${err}</span>`;
    }
  }, [currentLatex, extraction_type, outputFormat]);

  // Start editing
  const handleStartEdit = useCallback(() => {
    setEditedLatex(latex || text || '');
    setIsEditing(true);
  }, [latex, text]);

  // Reset to original
  const handleReset = useCallback(() => {
    setEditedLatex(latex || text || '');
  }, [latex, text]);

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
              {isEditing && extraction_type === 'formula' ? (
                <div className="space-y-2">
                  <textarea
                    value={editedLatex}
                    onChange={(e) => setEditedLatex(e.target.value)}
                    className="w-full h-24 p-3 bg-gray-100 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded-lg text-sm font-mono resize-none focus:outline-none focus:ring-2 focus:ring-primary-500"
                    placeholder="Enter LaTeX formula..."
                  />
                  {/* Live preview while editing */}
                  <div className="p-3 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg">
                    <div className="text-xs text-gray-500 mb-2">Live Preview:</div>
                    {editedLatex ? (
                      <div 
                        className="math-preview min-h-[40px] flex items-center justify-center"
                        dangerouslySetInnerHTML={{ 
                          __html: (() => {
                            try {
                              return katex.renderToString(editedLatex, {
                                throwOnError: false,
                                displayMode: true,
                              });
                            } catch {
                              return '<span class="text-red-500">Invalid LaTeX</span>';
                            }
                          })()
                        }}
                      />
                    ) : (
                      <div className="text-gray-400 text-center">Enter LaTeX above</div>
                    )}
                  </div>
                </div>
              ) : outputFormat === 'preview' && renderedLatex ? (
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
          <div className="flex items-center gap-2 mt-3 flex-wrap">
            {extraction_type === 'formula' && (
              <>
                {isEditing ? (
                  <button
                    onClick={handleReset}
                    className="flex items-center gap-2 px-3 py-1.5 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded-lg text-sm font-medium transition-colors"
                    title="Reset to original"
                  >
                    <RotateCcw className="w-4 h-4" />
                    Reset
                  </button>
                ) : (
                  <button
                    onClick={handleStartEdit}
                    className="flex items-center gap-2 px-3 py-1.5 bg-yellow-100 dark:bg-yellow-900 hover:bg-yellow-200 dark:hover:bg-yellow-800 text-yellow-700 dark:text-yellow-300 rounded-lg text-sm font-medium transition-colors"
                    title="Edit LaTeX formula"
                  >
                    <Edit2 className="w-4 h-4" />
                    Edit LaTeX
                  </button>
                )}
              </>
            )}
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
            <button
              onClick={() => setShowWordExport(true)}
              className="flex items-center gap-2 px-3 py-1.5 bg-blue-500 hover:bg-blue-600 text-white rounded-lg text-sm font-medium transition-colors"
              title="Export to Word document"
            >
              <FileText className="w-4 h-4" />
              Export to Word
            </button>
          </div>
        )}
      </div>

      {/* Word Export Dialog */}
      <WordExportDialog
        isOpen={showWordExport}
        onClose={() => setShowWordExport(false)}
        content={displayContent}
        contentType={extraction_type === 'formula' ? 'formula' : 'text'}
        rawLatex={extraction_type === 'formula' ? currentLatex : undefined}
      />
    </div>
  );
};

export default ExtractionBox;
