app.post('/login',
  passport.authenticate('local', { successRedirect: '/',
                                   failureRedirect: '/login',
                                   failureFlash: true })
);

app.post('/signup', (req, res) => {
  const { username, password } = req.body;

  const newUser = new User({ username, password });
  newUser.save((err) => {
    if (err) {
      console.error(err);
      res.redirect('/signup');
    } else {
      res.redirect('/login');
    }
  });
});
