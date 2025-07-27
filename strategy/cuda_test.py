import cupy as cp

x = cp.array([1, 2, 3])
print(x * 7)

df = {"c": cp.asarray([1, 2]), "b": cp.asarray([3, 4])}
# import cudf
# df = cudf.DataFrame({"a": [1, 2], "b": [3, 4]})
print(df, type(cp.asarray([1, 2])))
