const isAuthenticated = (req, res, next) => {
    if (req.isAuthenticated()) {
      return next();
    }
    res.redirect('/login');
  };
  
  app.get('/protected-route', isAuthenticated, (req, res) => {
    res.send('This route is protected!');
  });
  