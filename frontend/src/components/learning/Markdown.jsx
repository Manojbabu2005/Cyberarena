/**
 * FILE: src/components/learning/Markdown.jsx
 *
 * PURPOSE:
 *   Renders lesson content written in Markdown (headings, lists, tables,
 *   code blocks, images, links).
 *
 * SECURITY:
 *   react-markdown builds React elements instead of injecting HTML, and it
 *   ignores raw HTML in the source by default (we do not enable rehype-raw).
 *   Its default urlTransform drops javascript: and other unsafe URLs. So an
 *   instructor cannot inject <script> or event handlers into a lesson (XSS).
 *   External links open in a new tab with rel="noopener noreferrer".
 */
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import "./Markdown.css";

const components = {
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noopener noreferrer">
      {children}
    </a>
  ),
  // Long code lines scroll sideways; tabIndex lets keyboard users scroll them too.
  pre: ({ children }) => <pre tabIndex={0}>{children}</pre>,
  img: ({ src, alt }) => <img src={src} alt={alt || ""} loading="lazy" />,
};

export function Markdown({ children }) {
  return (
    <div className="ca-markdown">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {children || ""}
      </ReactMarkdown>
    </div>
  );
}
