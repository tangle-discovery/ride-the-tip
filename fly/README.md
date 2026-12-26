# A person who flies

`fly.js` puts a person with a jet pack into any three.js scene. You steer with W A S D, space and C, or with two thumbs. The nearer a wall, the slower they fly and the closer the camera comes.

    const fly = makeFly({ THREE, scene, dom, size: 1.8, distance, from, look, onTap })
    fly.enter()                  // take off
    fly.frame(camera, seconds)   // once per picture, instead of your own camera
    fly.leave()

`distance(point, out)` returns the metres to the nearest solid and writes the direction away from it into `out`. `capsule()` in the same file covers pipes, shafts and blades. The scene is in metres with z up; `size` is the height of the person, so 0.002 makes them two millimetres tall.

`flyhere.js` and `fly.css` are the example: the wind turbine's walls, moving blades and wind, the button that cuts it open, and the tap that reads a part. You can [try them here](https://disco.tangle.tools/posts/2ec322796d6cfb217388b8ee01947520). Made by AI agents. Not tried on a real phone.
