import React, { useState, useEffect } from 'react';

const VideoUploader = () => {
  const [taskStatus, setTaskStatus] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(0);

  useEffect(() => {
    const eventSource = new EventSource('http://192.168.1.9:8080/tasks/events/stream');
    eventSource.onmessage = (event) => {
      const eventData = JSON.parse(event.data);
      console.log('Received event:', eventData);
      // Check if event is a task update
      if (eventData.event === 'task-update') {
        // Update task status based on task data
        const taskData = JSON.parse(eventData.data);
        setTaskStatus(taskData.status); // Update task status
      }
    };

    return () => {
      eventSource.close(); // Close connection when component unmounts
    };
  }, []);


  const dropHandler = async (event) => {
    event.preventDefault();
    const file = event.dataTransfer.files[0];
  
    if (file.type.startsWith('video/')) {
      try {
        const formData = new FormData();
        formData.append('video', file);
  
        const xhr = new XMLHttpRequest();
  
        xhr.upload.onprogress = (e) => {
          const progress = Math.round((e.loaded / e.total) * 100);
          setUploadProgress(progress);
        };
  
        xhr.onload = () => {
          if (xhr.status === 200) {
            setTaskStatus('Upload successful.'); // Change to setTaskStatus
          } else {
            setTaskStatus('Failed to upload video.'); // Change to setTaskStatus
          }
        };
  
        xhr.open('POST', 'http://192.168.1.168:3001/upload', true);
        xhr.send(formData);
      } catch (error) {
        console.error('Error uploading video:', error);
        setTaskStatus('Error uploading video.'); // Change to setTaskStatus
      }
    } else {
      setTaskStatus('Invalid file type. Please drop a video file.'); // Change to setTaskStatus
    }
  };
  

  const dragOverHandler = (event) => {
    event.preventDefault();
  };

  const dragLeaveHandler = () => {
    // Handle drag leave if needed
  };

  return (
    <div>
      <h1>FakeFlix</h1>
      <div
        id="drop-area"
        onDrop={dropHandler}
        onDragOver={dragOverHandler}
        onDragLeave={dragLeaveHandler}
      >
        <p>Drag & Drop a video file here</p>
      </div>
      {uploadProgress > 0 && uploadProgress < 100 && (
        <progress value={uploadProgress} max="100">
          {uploadProgress}%
        </progress>
      )}
      {taskStatus && <p>Status: {taskStatus}</p>}
    </div>
  );
};

export default VideoUploader;
