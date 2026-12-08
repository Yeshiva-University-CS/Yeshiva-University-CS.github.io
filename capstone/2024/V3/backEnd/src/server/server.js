// const express = require('express');
// const multer = require('multer');
// const cors = require('cors');
// const path = require('path');
// const fs = require('fs').promises; // Add this line
// const app = express();
// const port = 3001;

// app.use(cors());

// app.use('/fakeFlix-uploads', express.static(path.join(__dirname, 'fakeFlix-uploads')));

// const storage = multer.diskStorage({
//   destination: './fakeFlix-uploads',
//   filename: function (req, file, cb) {
//     cb(null, file.originalname);
//   },
// });

// const upload = multer({ storage: storage });

// app.post('/upload', upload.single('video'), (req, res) => {
//   res.status(200).send('Video uploaded successfully.');
// });

// // New endpoint to fetch the list of videos
// app.get('/videos', async (req, res) => {
//     const folderPath = path.join(__dirname, 'fakeFlix-uploads');
//     try {
//       const files = await fs.readdir(folderPath);
//       const videos = files.filter(file => file.endsWith('.mp4'));
//       res.json({ videos });
//     } catch (error) {
//       console.error('Error reading folder:', error);
//       res.status(500).json({ error: 'Internal Server Error' });
//     }
//   });

//   // New endpoint to handle video playback
//   app.get('/play/:video', (req, res) => {
//     const video = req.params.video;
//     const videoPath = path.join(__dirname, 'fakeFlix-uploads', video);
  
//     // Check if the file exists before serving
//     if (fs.existsSync(videoPath)) {
//       res.sendFile(videoPath);
//     } else {
//       res.status(404).send('Video not found.');
//     }
//   });
  
  

// app.listen(port, () => {
//   console.log(`Server is running on port ${port}`);
// });

// backend/server.js
const express = require('express');
const multer = require('multer');
const cors = require('cors');
const path = require('path');
const fs = require('fs').promises;

const app = express();
const port = 3001;

app.use(cors());

const storage = multer.diskStorage({
  destination: './fakeFlix-uploads',
  filename: function (req, file, cb) {
    cb(null, file.originalname);
  },
});

const upload = multer({ storage: storage });

app.post('/upload', upload.single('video'), (req, res) => {
  res.status(200).send('Video uploaded successfully.');
});

app.get('/videos', async (req, res) => {
  const folderPath = path.join(__dirname, 'fakeFlix-uploads');
  try {
    const files = await fs.readdir(folderPath);
    const videos = files.filter(file => file.endsWith('.mp4'));
    res.json({ videos });
  } catch (error) {
    console.error('Error reading folder:', error);
    res.status(500).json({ error: 'Internal Server Error' });
  }
});

app.get('/play/:video', (req, res) => {
  const video = req.params.video;
  const videoPath = path.join(__dirname, 'fakeFlix-uploads', video);

  if (fs.existsSync(videoPath)) {
    res.sendFile(videoPath);
  } else {
    res.status(404).send('Video not found.');
  }
});

app.listen(port, () => {
  console.log(`Server is running on port ${port}`);
});
