const mongoose = require('mongoose');

mongoose.connect('mongodb://localhost:27017/fakeflix', {
  useNewUrlParser: true,
  useUnifiedTopology: true,
});

const userSchema = new mongoose.Schema({
  username: String,
  password: String,
});

const User = mongoose.model('User', userSchema);
