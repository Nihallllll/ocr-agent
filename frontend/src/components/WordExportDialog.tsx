import { useState, useEffect, useCallback } from 'react';
import { X, FolderOpen, FileText, Loader2, Check, AlertCircle } from 'lucide-react';
import { useStore } from '../store';
import { wordApi, ContentBlock } from '../api';

interface WordExportDialogProps {
  isOpen: boolean;
  onClose: () => void;
  content: string;
  contentType: 'text' | 'formula' | 'html';
  rawLatex?: string;
}

const WordExportDialog = ({ isOpen, onClose, content, contentType, rawLatex }: WordExportDialogProps) => {
  const {
    wordExportPath,
    setWordExportPath,
    wordExportFileName,
    setWordExportFileName,
    isExporting,
    setIsExporting,
  } = useStore();

  const [pathValid, setPathValid] = useState<boolean | null>(null);
  const [pathError, setPathError] = useState<string>('');
  const [exportStatus, setExportStatus] = useState<'idle' | 'success' | 'error'>('idle');
  const [exportMessage, setExportMessage] = useState('');
  const [useAutoName, setUseAutoName] = useState(true);

  // Load default path on mount
  useEffect(() => {
    if (isOpen && !wordExportPath) {
      loadDefaultPath();
    }
  }, [isOpen]);

  // Auto-generate filename
  useEffect(() => {
    if (useAutoName) {
      const timestamp = new Date().toISOString().slice(0, 19).replace(/[:-]/g, '');
      const prefix = contentType === 'formula' ? 'formula' : 'ocr_document';
      setWordExportFileName(`${prefix}_${timestamp}`);
    }
  }, [useAutoName, contentType]);

  const loadDefaultPath = async () => {
    try {
      const result = await wordApi.getDefaultPath();
      if (result.path) {
        setWordExportPath(result.path);
        setPathValid(result.exists);
      }
    } catch (error) {
      console.error('Failed to get default path:', error);
    }
  };

  const validatePath = useCallback(async (path: string) => {
    if (!path) {
      setPathValid(false);
      setPathError('Path is required');
      return;
    }

    try {
      const result = await wordApi.validatePath(path);
      setPathValid(result.writable);
      if (!result.exists) {
        setPathError('Path does not exist');
      } else if (!result.is_directory) {
        setPathError('Path is not a directory');
      } else if (!result.writable) {
        setPathError('Path is not writable');
      } else {
        setPathError('');
      }
    } catch (error) {
      setPathValid(false);
      setPathError('Failed to validate path');
    }
  }, []);

  // Validate path when it changes
  useEffect(() => {
    const timer = setTimeout(() => {
      if (wordExportPath) {
        validatePath(wordExportPath);
      }
    }, 500);
    return () => clearTimeout(timer);
  }, [wordExportPath, validatePath]);

  const handleExport = async () => {
    if (!pathValid || !wordExportFileName) {
      return;
    }

    setIsExporting(true);
    setExportStatus('idle');
    setExportMessage('');

    try {
      let result;

      if (contentType === 'formula' && rawLatex) {
        // Export formula
        result = await wordApi.quickExport(
          wordExportPath,
          wordExportFileName,
          rawLatex,
          'formula'
        );
      } else if (contentType === 'html') {
        // Parse HTML content into blocks
        const blocks = parseHtmlToBlocks(content);
        result = await wordApi.createDocument(
          wordExportPath,
          wordExportFileName,
          blocks,
          wordExportFileName
        );
      } else {
        // Plain text export
        result = await wordApi.quickExport(
          wordExportPath,
          wordExportFileName,
          content,
          'text'
        );
      }

      if (result.success) {
        setExportStatus('success');
        setExportMessage(`Document saved to: ${result.file_path}`);
      } else {
        setExportStatus('error');
        setExportMessage(result.message);
      }
    } catch (error) {
      setExportStatus('error');
      setExportMessage(error instanceof Error ? error.message : 'Export failed');
    } finally {
      setIsExporting(false);
    }
  };

  // Parse HTML content into content blocks
  const parseHtmlToBlocks = (html: string): ContentBlock[] => {
    const blocks: ContentBlock[] = [];
    const parser = new DOMParser();
    const doc = parser.parseFromString(html, 'text/html');

    const processNode = (node: Element) => {
      const tagName = node.tagName.toLowerCase();

      if (tagName.match(/^h[1-6]$/)) {
        const level = parseInt(tagName[1]);
        blocks.push({
          type: 'heading',
          content: node.textContent || '',
          level,
        });
      } else if (tagName === 'p') {
        const text = node.textContent || '';
        if (text.trim()) {
          // Check if it contains a math container
          const mathContainer = node.querySelector('.math-container');
          if (mathContainer) {
            // Extract LaTeX from data attribute or content
            const latex = mathContainer.getAttribute('data-latex') || node.textContent || '';
            blocks.push({
              type: 'formula',
              content: latex,
            });
          } else {
            blocks.push({
              type: 'paragraph',
              content: text,
            });
          }
        }
      } else if (tagName === 'div' && node.classList.contains('math-container')) {
        // Math container div
        const latex = node.getAttribute('data-latex') || node.textContent || '';
        blocks.push({
          type: 'formula',
          content: latex,
        });
      }
    };

    // Process body children
    const body = doc.body;
    body.childNodes.forEach((child) => {
      if (child.nodeType === Node.ELEMENT_NODE) {
        processNode(child as Element);
      } else if (child.nodeType === Node.TEXT_NODE) {
        const text = child.textContent?.trim();
        if (text) {
          blocks.push({
            type: 'paragraph',
            content: text,
          });
        }
      }
    });

    // If no blocks were parsed, add the entire content as a paragraph
    if (blocks.length === 0 && content.trim()) {
      // Strip HTML tags for plain text
      const div = document.createElement('div');
      div.innerHTML = content;
      blocks.push({
        type: 'paragraph',
        content: div.textContent || content,
      });
    }

    return blocks;
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-xl w-full max-w-lg mx-4">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
          <div className="flex items-center gap-2">
            <FileText className="w-5 h-5 text-blue-500" />
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
              Export to Word
            </h2>
          </div>
          <button
            onClick={onClose}
            className="p-1 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
          >
            <X className="w-5 h-5 text-gray-500" />
          </button>
        </div>

        {/* Content */}
        <div className="p-4 space-y-4">
          {/* Path Input */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Save Location
            </label>
            <div className="flex gap-2">
              <div className="flex-1 relative">
                <input
                  type="text"
                  value={wordExportPath}
                  onChange={(e) => setWordExportPath(e.target.value)}
                  placeholder="C:\Users\...\Documents"
                  className={`w-full px-3 py-2 border rounded-lg text-sm focus:outline-none focus:ring-2 
                    ${pathValid === true ? 'border-green-500 focus:ring-green-500' : 
                      pathValid === false ? 'border-red-500 focus:ring-red-500' : 
                      'border-gray-300 dark:border-gray-600 focus:ring-blue-500'}
                    bg-white dark:bg-gray-700 text-gray-900 dark:text-white`}
                />
                {pathValid !== null && (
                  <span className="absolute right-3 top-1/2 -translate-y-1/2">
                    {pathValid ? (
                      <Check className="w-4 h-4 text-green-500" />
                    ) : (
                      <AlertCircle className="w-4 h-4 text-red-500" />
                    )}
                  </span>
                )}
              </div>
              <button
                onClick={loadDefaultPath}
                className="px-3 py-2 bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 rounded-lg"
                title="Reset to Documents folder"
              >
                <FolderOpen className="w-4 h-4" />
              </button>
            </div>
            {pathError && (
              <p className="text-xs text-red-500 mt-1">{pathError}</p>
            )}
          </div>

          {/* Filename Input */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              File Name
            </label>
            <div className="flex gap-2 items-center">
              <input
                type="text"
                value={wordExportFileName}
                onChange={(e) => {
                  setWordExportFileName(e.target.value);
                  setUseAutoName(false);
                }}
                placeholder="document_name"
                className="flex-1 px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              />
              <span className="text-sm text-gray-500">.docx</span>
            </div>
            <label className="flex items-center gap-2 mt-2 text-xs text-gray-500">
              <input
                type="checkbox"
                checked={useAutoName}
                onChange={(e) => setUseAutoName(e.target.checked)}
                className="rounded"
              />
              Auto-generate filename with timestamp
            </label>
          </div>

          {/* Content Preview */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Content Preview
            </label>
            <div className="p-3 bg-gray-50 dark:bg-gray-900 rounded-lg border border-gray-200 dark:border-gray-700 max-h-32 overflow-y-auto">
              <p className="text-xs text-gray-600 dark:text-gray-400 whitespace-pre-wrap">
                {contentType === 'formula' ? (
                  <>
                    <span className="font-medium">Formula (LaTeX):</span>
                    <br />
                    {rawLatex || content}
                  </>
                ) : contentType === 'html' ? (
                  <>
                    <span className="font-medium">Editor Content (HTML → Word):</span>
                    <br />
                    {content.replace(/<[^>]*>/g, ' ').slice(0, 200)}...
                  </>
                ) : (
                  <>
                    <span className="font-medium">Text:</span>
                    <br />
                    {content.slice(0, 200)}{content.length > 200 ? '...' : ''}
                  </>
                )}
              </p>
            </div>
          </div>

          {/* Status Message */}
          {exportStatus !== 'idle' && (
            <div className={`p-3 rounded-lg text-sm ${
              exportStatus === 'success' 
                ? 'bg-green-50 dark:bg-green-900/20 text-green-700 dark:text-green-400' 
                : 'bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-400'
            }`}>
              {exportMessage}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 p-4 border-t border-gray-200 dark:border-gray-700">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg"
          >
            Cancel
          </button>
          <button
            onClick={handleExport}
            disabled={isExporting || !pathValid || !wordExportFileName}
            className="flex items-center gap-2 px-4 py-2 bg-blue-500 hover:bg-blue-600 disabled:bg-blue-400 text-white rounded-lg text-sm font-medium"
          >
            {isExporting ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Exporting...
              </>
            ) : (
              <>
                <FileText className="w-4 h-4" />
                Export to Word
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

export default WordExportDialog;
