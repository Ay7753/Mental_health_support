import React from 'react';
import ReactMarkdown from 'react-markdown';
import '../css/Report.css'; // Import the styles

const DoctorReport = ({ reportText }) => {
  if (!reportText) return null;

  return (
    <>
      <h2 className='text-center'>Doctor's Report</h2>
      <div className="doctor-report-container">
          <p>This report is generated based on the conversation.</p>

          <div className="student-report p-4 border rounded bg-light">
              <ReactMarkdown>{reportText}</ReactMarkdown>
          </div>
      </div>
    </>
  );
};

export default DoctorReport;