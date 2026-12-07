import React from 'react';

// Catches any render error in children and shows a friendly fallback
// instead of unmounting the whole app (blank page).
export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error, info) {
    // visible in the browser console for debugging, app keeps running
    console.error('UI error caught by ErrorBoundary:', error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="error-fallback">
          <div style={{ fontSize: '2rem' }}>🛠️</div>
          <p>Something went wrong while displaying this section.</p>
          <button onClick={() => this.setState({ hasError: false })}>
            Try again
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
