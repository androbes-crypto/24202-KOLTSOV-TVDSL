function expr(a: int, b: int, c: int, d: int) returns (r: int)
{
  var x = a + b;
  var y = x + x;
  r = (a + b) * (c - d * 2) + (a - b) * (c + d) + y * 1;
}
