import { useState, useEffect, useCallback } from 'react';
import {
  FileText,
  Plus,
  Download,
  Trash2,
  ChevronDown,
  Loader2,
  GripVertical,
  X,
} from 'lucide-react';
import { useStore } from '../store';
import { documentApi, pageApi, exportApi } from '../api';

const PageManager = () => {
  const {
    currentDocument,
    setCurrentDocument,
    pages,
    setPages,
    currentPageId,
    setCurrentPageId,
    setEditorContent,
    isExporting,
    setIsExporting,
  } = useStore();

  const [showDropdown, setShowDropdown] = useState(false);
  const [showPageList, setShowPageList] = useState(false);
  const [documents, setDocuments] = useState<Array<{ id: number; name: string }>>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [newDocName, setNewDocName] = useState('');
  const [showNewDocInput, setShowNewDocInput] = useState(false);

  // Fetch documents on mount
  useEffect(() => {
    fetchDocuments();
  }, []);

  // Fetch pages when document changes
  useEffect(() => {
    if (currentDocument) {
      fetchPages(currentDocument.id);
    }
  }, [currentDocument]);

  const fetchDocuments = async () => {
    try {
      const docs = await documentApi.getAll();
      setDocuments(docs);
    } catch (error) {
      console.error('Failed to fetch documents:', error);
    }
  };

  const fetchPages = async (documentId: number) => {
    try {
      const pageList = await pageApi.getAll(documentId);
      setPages(pageList);
      if (pageList.length > 0 && !currentPageId) {
        loadPage(pageList[0]);
      }
    } catch (error) {
      console.error('Failed to fetch pages:', error);
    }
  };

  const loadPage = (page: { id: number; content: string }) => {
    setCurrentPageId(page.id);
    setEditorContent(page.content);
  };

  const createDocument = async () => {
    if (!newDocName.trim()) return;
    
    setIsLoading(true);
    try {
      const doc = await documentApi.create(newDocName.trim());
      setCurrentDocument(doc);
      setDocuments([doc, ...documents]);
      setPages([]);
      setCurrentPageId(null);
      setEditorContent('');
      setNewDocName('');
      setShowNewDocInput(false);
      setShowDropdown(false);
    } catch (error) {
      console.error('Failed to create document:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const selectDocument = async (doc: { id: number; name: string }) => {
    setIsLoading(true);
    try {
      const fullDoc = await documentApi.get(doc.id);
      setCurrentDocument(fullDoc);
      setShowDropdown(false);
    } catch (error) {
      console.error('Failed to load document:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const createPage = async () => {
    if (!currentDocument) return;
    
    setIsLoading(true);
    try {
      const page = await pageApi.create(currentDocument.id, '<p></p>');
      setPages([...pages, page]);
      loadPage(page);
    } catch (error) {
      console.error('Failed to create page:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const deletePage = async (pageId: number) => {
    if (!currentDocument) return;
    
    try {
      await pageApi.delete(currentDocument.id, pageId);
      const newPages = pages.filter(p => p.id !== pageId);
      setPages(newPages);
      if (currentPageId === pageId) {
        if (newPages.length > 0) {
          loadPage(newPages[0]);
        } else {
          setCurrentPageId(null);
          setEditorContent('');
        }
      }
    } catch (error) {
      console.error('Failed to delete page:', error);
    }
  };

  const exportDocument = useCallback(async (format: 'pdf' | 'text', deleteAfter: boolean = false) => {
    if (!currentDocument) return;
    
    setIsExporting(true);
    try {
      const result = await exportApi.exportDocument(currentDocument.id, format, deleteAfter);
      
      if (result.success && result.file_path) {
        // Extract filename from path
        const filename = result.file_path.split(/[/\\]/).pop() || 'export';
        
        // Download the file
        const downloadUrl = exportApi.downloadUrl(filename);
        window.open(downloadUrl, '_blank');
        
        if (deleteAfter) {
          // Clear current document
          setCurrentDocument(null);
          setPages([]);
          setCurrentPageId(null);
          setEditorContent('');
          fetchDocuments();
        }
      }
    } catch (error) {
      console.error('Export failed:', error);
    } finally {
      setIsExporting(false);
    }
  }, [currentDocument, setCurrentDocument, setPages, setCurrentPageId, setEditorContent, setIsExporting]);

  return (
    <div className="flex items-center gap-2">
      {/* Document Selector */}
      <div className="relative">
        <button
          onClick={() => setShowDropdown(!showDropdown)}
          className="flex items-center gap-2 px-3 py-2 bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 rounded-lg text-sm font-medium transition-colors"
        >
          <FileText className="w-4 h-4" />
          <span className="max-w-[150px] truncate">
            {currentDocument?.name || 'Select Document'}
          </span>
          <ChevronDown className="w-4 h-4" />
        </button>

        {showDropdown && (
          <div className="absolute top-full right-0 mt-1 w-64 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg shadow-lg z-20">
            {/* New Document Input */}
            {showNewDocInput ? (
              <div className="p-2 border-b border-gray-200 dark:border-gray-700">
                <input
                  type="text"
                  value={newDocName}
                  onChange={(e) => setNewDocName(e.target.value)}
                  placeholder="Document name..."
                  className="w-full px-3 py-2 text-sm border border-gray-300 dark:border-gray-600 rounded bg-white dark:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-primary-500"
                  autoFocus
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') createDocument();
                    if (e.key === 'Escape') setShowNewDocInput(false);
                  }}
                />
                <div className="flex gap-2 mt-2">
                  <button
                    onClick={createDocument}
                    disabled={!newDocName.trim() || isLoading}
                    className="flex-1 px-3 py-1 bg-primary-500 text-white rounded text-sm disabled:opacity-50"
                  >
                    {isLoading ? <Loader2 className="w-4 h-4 animate-spin mx-auto" /> : 'Create'}
                  </button>
                  <button
                    onClick={() => setShowNewDocInput(false)}
                    className="px-3 py-1 bg-gray-200 dark:bg-gray-700 rounded text-sm"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              <button
                onClick={() => setShowNewDocInput(true)}
                className="w-full flex items-center gap-2 px-4 py-2 text-left text-sm hover:bg-gray-100 dark:hover:bg-gray-700 border-b border-gray-200 dark:border-gray-700"
              >
                <Plus className="w-4 h-4" />
                New Document
              </button>
            )}

            {/* Document List */}
            <div className="max-h-48 overflow-y-auto">
              {documents.map((doc) => (
                <button
                  key={doc.id}
                  onClick={() => selectDocument(doc)}
                  className={`w-full flex items-center justify-between px-4 py-2 text-left text-sm hover:bg-gray-100 dark:hover:bg-gray-700 ${
                    currentDocument?.id === doc.id ? 'bg-primary-50 dark:bg-primary-900/20' : ''
                  }`}
                >
                  <span className="truncate">{doc.name}</span>
                </button>
              ))}
              {documents.length === 0 && !showNewDocInput && (
                <div className="px-4 py-3 text-sm text-gray-500 text-center">
                  No documents yet
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Page Navigator */}
      {currentDocument && (
        <>
          <div className="relative">
            <button
              onClick={() => setShowPageList(!showPageList)}
              className="flex items-center gap-2 px-3 py-2 bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 rounded-lg text-sm font-medium transition-colors"
            >
              <span>
                Page {currentPageId ? pages.findIndex(p => p.id === currentPageId) + 1 : 0} / {pages.length}
              </span>
              <ChevronDown className="w-4 h-4" />
            </button>

            {showPageList && (
              <div className="absolute top-full right-0 mt-1 w-48 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg shadow-lg z-20">
                <button
                  onClick={createPage}
                  className="w-full flex items-center gap-2 px-4 py-2 text-left text-sm hover:bg-gray-100 dark:hover:bg-gray-700 border-b border-gray-200 dark:border-gray-700"
                >
                  <Plus className="w-4 h-4" />
                  Add Page
                </button>
                <div className="max-h-48 overflow-y-auto">
                  {pages.map((page, index) => (
                    <div
                      key={page.id}
                      className={`flex items-center justify-between px-4 py-2 hover:bg-gray-100 dark:hover:bg-gray-700 ${
                        currentPageId === page.id ? 'bg-primary-50 dark:bg-primary-900/20' : ''
                      }`}
                    >
                      <button
                        onClick={() => {
                          loadPage(page);
                          setShowPageList(false);
                        }}
                        className="flex-1 text-left text-sm"
                      >
                        <GripVertical className="w-3 h-3 inline mr-2 text-gray-400" />
                        Page {index + 1}
                      </button>
                      {pages.length > 1 && (
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            deletePage(page.id);
                          }}
                          className="p-1 hover:bg-red-100 dark:hover:bg-red-900/20 rounded text-red-500"
                        >
                          <X className="w-3 h-3" />
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Export Button */}
          <button
            onClick={() => exportDocument('pdf', true)}
            disabled={isExporting || pages.length === 0}
            className="flex items-center gap-2 px-3 py-2 bg-green-500 hover:bg-green-600 disabled:bg-green-400 text-white rounded-lg text-sm font-medium transition-colors"
            title="Export to PDF and delete"
          >
            {isExporting ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Download className="w-4 h-4" />
            )}
            Export PDF
          </button>
        </>
      )}
    </div>
  );
};

export default PageManager;
