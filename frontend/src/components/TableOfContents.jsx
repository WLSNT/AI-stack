import React, { useEffect, useState } from 'react';
import './TableOfContents.css';

export default function TableOfContents({ content }) {
    const [headers, setHeaders] = useState([]);

    useEffect(() => {
        if (!content) return;

        // Parse headers from markdown content
        const lines = content.split('\n');
        const extractedHeaders = [];

        lines.forEach((line) => {
            const match = line.match(/^(#{1,3})\s+(.+)$/);
            if (match) {
                const level = match[1].length;
                const text = match[2].trim();
                // Generate a simple slug (should match rehype-slug behavior roughly)
                const id = text
                    .toLowerCase()
                    .replace(/[^a-z0-9]+/g, '-')
                    .replace(/(^-|-$)+/g, '');

                extractedHeaders.push({ level, text, id });
            }
        });

        setHeaders(extractedHeaders);
    }, [content]);

    const scrollToHeader = (id) => {
        const element = document.getElementById(id);
        if (element) {
            element.scrollIntoView({ behavior: 'smooth' });
        }
    };

    if (headers.length === 0) return null;

    return (
        <div className="toc-container">
            <div className="toc-title">Contents</div>
            <div className="toc-list">
                {headers.map((header, index) => (
                    <div
                        key={index}
                        className={`toc-item level-${header.level}`}
                        onClick={() => scrollToHeader(header.id)}
                    >
                        {header.text}
                    </div>
                ))}
            </div>
        </div>
    );
}
