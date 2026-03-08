import { useState, useEffect } from 'react';
import { Moon, Sun } from 'lucide-react';
import ImagePanel from './components/ImagePanel';
import CKEditorPanel from './components/CKEditorPanel';
import ExtractionBox from './components/ExtractionBox';
import PageManager from './components/PageManager';
import { useStore } from './store';

function App() {
  const { darkMode, toggleDarkMode, extractionResult } = useStore();

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  return (
    <div className={`min-h-screen ${darkMode ? 'dark bg-gray-900' : 'bg-gray-100'}`}>
      {/* Header */}
      <header className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 px-6 py-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold text-gray-900 dark:text-white">
              📝 OCR Agent
            </h1>
            <span className="text-sm text-gray-500 dark:text-gray-400">
              Extract text & formulas from images
            </span>
          </div>
          <div className="flex items-center gap-4">
            <PageManager />
            <button
              onClick={toggleDarkMode}
              className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
              title={darkMode ? 'Switch to light mode' : 'Switch to dark mode'}
            >
              {darkMode ? (
                <Sun className="w-5 h-5 text-yellow-500" />
              ) : (
                <Moon className="w-5 h-5 text-gray-600" />
              )}
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex h-[calc(100vh-60px)]">
        {/* Left Panel - Image Viewer */}
        <div className="w-1/2 flex flex-col border-r border-gray-200 dark:border-gray-700">
          <ImagePanel />
          
          {/* Extraction Box - Shows when there's a result */}
          {extractionResult && (
            <div className="border-t border-gray-200 dark:border-gray-700">
              <ExtractionBox />
            </div>
          )}
        </div>

        {/* Right Panel - Editor */}
        <div className="w-1/2 flex flex-col">
          <CKEditorPanel />
        </div>
      </main>
    </div>
  );
}

export default App;
