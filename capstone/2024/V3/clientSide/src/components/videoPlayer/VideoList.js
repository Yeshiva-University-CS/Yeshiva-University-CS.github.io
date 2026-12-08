// VideoList.js
import React, { useState, useEffect } from 'react';
import VideoJS from '../videoExecutor/VideoJS';

const VideoList = () => {
  const [videoList, setVideoList] = useState([]);

  useEffect(() => {
    const fetchVideoList = async () => {
      try {
        const response = await fetch('http://192.168.1.9:8080/video/getAllVideos');
        if (!response.ok) {
          throw new Error(`HTTP error! Status: ${response.status}`);
        }
        const data = await response.json();
        setVideoList(data);
      } catch (error) {
        console.error('Error fetching video list:', error);
      }
    };

    fetchVideoList();
  }, []);

  return (
    <div>
      <h1>Video List</h1>
      <ul>
        {videoList.map((video, index) => (
          <li key={index}>
            <VideoJS
              options={{
                autoplay: false,
                sources: [
                  {
                    src: `http://192.168.1.168:8080/video/${encodeURIComponent(video.videoName)}/master_playlist.m3u8`,
                    type: 'application/x-mpegURL',
                  },
                ],
              }}
              videoName={video.videoName} // Pass the video name as prop
            />
          </li>
        ))}
      </ul>
    </div>
  );
};

export default VideoList;
